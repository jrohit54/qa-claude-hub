# Contributing

## How to Add a Plugin

Use the share-skill plugin to add your personal skills to the marketplace:

1. Install it (if you haven't already):
   ```
   /plugin install share-skill@qa-team
   ```

2. Run the wizard:
   ```
   /share-skill
   ```

3. Follow the interactive prompts. The wizard handles:
   - Plugin directory and file structure
   - `plugin.json` creation
   - `README.md` generation
   - `marketplace.json` update
   - Root README table update
   - Branch, commit, push, and PR

## Plugin Structure Reference

For context on what the wizard generates:

```
<plugin-name>/
├── .claude-plugin/
│   └── plugin.json           # name, description, version, author
├── README.md                 # Single entry point for all documentation
└── skills/
    └── <skill-name>/
        └── SKILL.md          # Skill definition with frontmatter
```

### plugin.json

```json
{
  "name": "<plugin-name>",
  "description": "<one-line description>",
  "version": "1.0.0",
  "author": { "name": "QA Tribe" }
}
```

### README.md convention

Each plugin's README should include:

1. **Title and description** - what the plugin does
2. **Prerequisites** - integrations, tokens, MCPs needed (if any)
3. **Installation** - `/plugin install <name>@qa-team`
4. **Skills included** - slash commands and what they do
5. **How it works** - usage flow
6. **What's in the box** - file tree

### Updating an existing plugin

- Bump the `version` in `plugin.json` with every change
- Update the plugin's `README.md` if behavior changed
- Update the root `README.md` table if the description or skills list changed

See any existing plugin directory for a live example.
