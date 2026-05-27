## Contract Testing / Pact

When any work involves Pact, pact-broker, can-i-deploy, record-deployment, consumer tests,
provider verification, or QAT-* tickets whose subject is contract testing:

1. Use the pact@qa-team plugin skills — invoke `/pact:help` first if unsure which skill to use
2. For autonomous multi-step tasks (auditing multiple services, PR review, batch diagnosis),
   use `@pact-specialist` directly
3. For quick infra operations (publish, can-i-deploy, record-deployment, webhooks),
   use `/pact:pact` or `/pact:infra`

### This repo's contract testing context

- **Service name** (as registered in pact-broker): <fill in>
- **Role**: <consumer | provider | both>
- **Pact library**: <e.g. "pact gem 1.9.3" or "pact-jvm 4.6.2">
- **Consumer of**: <list provider services, or "n/a">
- **Provider for**: <list consumer services, or "n/a">
- **Pact files location**: <e.g. "spec/pacts/" or "target/pacts/">
- **CI workflow**: <path to contract testing workflow, e.g. ".github/workflows/contract_tests.yml">

### Pact Nirvana status

Run `/pact:assess` to generate `.claude/pact-context.md` with the current readiness assessment.
Run `/pact:review` for a full dimension-by-dimension audit of this service's contract test setup.

<!-- OPTIONAL INSTALL BLOCK — include this if pact@qa-team is not yet installed by all contributors -->
<!--
## Installing the pact plugin (required once per developer machine)

```bash
claude plugin install pact@qa-team
```

Or if using Claude Code IDE extension: open the command palette → "Claude: Install Plugin" → enter "pact@qa-team".

After installing, verify with: `claude plugin list | grep pact`
-->
