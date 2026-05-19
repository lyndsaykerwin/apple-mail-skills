# `apple-mail-config.json` — what goes in it

A tiny per-project file that tells the toolkit which Apple Mail account to use and how to label the project in its outputs. Copy `apple-mail-config-template.json` into the root of any project folder where you want to use the toolkit, rename it to `apple-mail-config.json`, and fill in the two fields.

## The two fields

**`workspace_id`** — a short label for this project. The toolkit uses it as a tag in logs and outputs so you can tell which workspace produced what. Pick something short and lowercase, like `ascendx`, `personal`, `client-acme`, or `side-project`. This is NOT something Apple Mail knows about — it's just for you.

**`account_name`** — the exact label Apple Mail uses for the account this workspace should read. Open Apple Mail → Mail menu → Settings → Accounts. The **Description** field for an account is its label. Common values are `Exchange`, `Google`, `iCloud`. **Case-sensitive** — `exchange` will not match `Exchange`. Copy it character-for-character from Apple Mail's settings.

## Example — AscendX setup

```json
{
  "workspace_id": "ascendx",
  "account_name": "Exchange"
}
```

## Example — personal Gmail setup

```json
{
  "workspace_id": "personal",
  "account_name": "Google"
}
```

## Where to put the file

Inside the project folder where you'll be using the toolkit. For example:

- `~/Documents/Ascendx-Investment-Agent/apple-mail-config.json`
- `~/Documents/side-projects/blog/apple-mail-config.json`

The toolkit looks for `apple-mail-config.json` in the current working directory first, then walks up parent folders until it finds one. So you can put it in a parent folder if multiple subprojects share the same mailbox — but most people just put one per project root.

## Troubleshooting

**"The toolkit says it can't find my mail account."**
Capitalization, spaces, and punctuation in `account_name` have to match exactly what Apple Mail shows in Settings → Accounts → Description. Open Mail's settings, copy the Description field, paste into the JSON.

**"I have two accounts and want them both."**
Currently the toolkit reads one account per workspace. Either set up two workspaces (two project folders, two config files, two `workspace_id`s) or merge the accounts in Apple Mail. A multi-account setup is on the V2 roadmap.
