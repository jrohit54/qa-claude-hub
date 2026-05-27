---
title: Ruby / Pact Ruby Setup Guide — YourCompany Reference
---

# Ruby Setup Guide: pact-ruby

Stack: Ruby 3+, Bundler, Rails or Sinatra, RSpec.

---

## Gemfile Dependencies

Add to your `Gemfile`:

```ruby
group :test do
  gem 'pact', '~> 1.64'       # consumer tests + provider verification
  gem 'pact-support', '~> 1.21'
end
```

Run `bundle install` after adding.

Check for the latest version at: https://rubygems.org/gems/pact

---

## File Layout

```
spec/
├── pact/
│   └── {consumer_name}_pact_{provider_name}_spec.rb   ← consumer tests
├── service_consumers/
│   └── pact_helper.rb                                  ← provider verification config
└── pacts/
    └── {Consumer}-{Provider}.json                      ← generated pact files (gitignore recommended)
```

Add `spec/pacts/` to `.gitignore` — pact files are generated artefacts, not source files. They travel via the Pact Broker.

---

## Rakefile: add pact:verify task

Add to your `Rakefile`:

```ruby
require 'pact/tasks'
```

This provides:
- `rake pact:verify` — run provider verification against all configured pacts
- `rake pact:verify:at[URL]` — verify a specific pact URL (used by webhook-triggered runs)

---

## Running Tests

```bash
# Consumer: generate pact files
bundle exec rspec spec/pact/

# Check generated pact files
cat spec/pacts/{Consumer}-{Provider}.json

# Provider: verify against all configured pacts
bundle exec rake pact:verify

# Provider: verify a specific pact (targeted, used by webhooks)
PACT_URL="http://pact-broker.../pacts/..." bundle exec rake pact:verify
```

---

## Provider Application Setup

The `pact_helper.rb` passes your Rack app to the verifier. The verifier starts the app on a random port and replays each interaction against it.

**Rails:**
```ruby
app { Rails.application }
```

**Sinatra:**
```ruby
app { MyApp.new }
```

**Rack:**
```ruby
app { MyRackApp.new }
```

The app must be runnable without external services — use VCR cassettes or WebMock for downstream calls, and a test database populated via provider states.

---

## Provider States

Provider states are defined at the bottom of `pact_helper.rb`. The string in `provider_state '...'` must exactly match the string in the consumer's `.given('...')`.

```ruby
provider_state 'a product with id 123 exists' do
  set_up do
    Product.create!(id: 123, name: 'Test Product', active: true)
  end
  tear_down do
    Product.where(id: 123).destroy_all
  end
end
```

**Database setup tips:**
- Use DatabaseCleaner with `:transaction` strategy in non-Pact tests and `:truncation` in Pact tests.
- Or call `ActiveRecord::Base.connection.truncate_tables(...)` in `tear_down` for fast cleanup.
- Factory Bot works well in `set_up` blocks.

---

## Authentication

The broker is publicly readable — credentials are required only for publishing and verification result publishing.

**Correct configuration:**
```ruby
pact_broker_base_url(
  'http://pact-broker.yourcompany.com',
  { username: ENV.fetch('PACT_BROKER_USERNAME'),
    password: ENV.fetch('PACT_BROKER_PASSWORD') }
)
```

**Never use ENV[] without fetch** — `ENV[]` returns nil silently if the variable is not set. `ENV.fetch(...)` raises a clear error immediately.

---

## Gemfile.lock and CI

Check `Gemfile.lock` into source control. Pin the pact gem version in Gemfile.lock to avoid unexpected breaks from upstream pact-ruby releases.

In CI, run `bundle install --deployment` (uses Gemfile.lock exactly) rather than `bundle update`.

---

## Common Errors and Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `Pact file not found` | Tests didn't run or errored before writing file | Check RSpec output for errors before the pact expectation |
| `Consumer version not set` | `GIT_COMMIT` not exported | `export GIT_COMMIT=$(git rev-parse HEAD)` |
| `No provider state found for: X` | Provider missing `provider_state` block | Add `provider_state 'X' do ... end` matching the exact string |
| `401 Unauthorized` on publish | Wrong credentials | Check env vars with `echo $PACT_BROKER_USERNAME` |
| Provider verification passes locally but fails in CI | App starts differently — missing env or config | Check test app configuration and make sure it runs in CI environment |
| `Pact files contain duplicate interactions` | Same `.given().upon_receiving()` pair defined twice | Each interaction must have a unique description within a provider state |

---

## Minimal Local Environment File

Create `.env.local` (gitignored):

```bash
# .env.local — never commit
export PACT_BROKER_USERNAME=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username")
export PACT_BROKER_PASSWORD=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password")
export GIT_COMMIT=$(git rev-parse HEAD)
export GIT_BRANCH=$(git branch --show-current)
# Usage: source .env.local && bundle exec rake pact:verify
```
