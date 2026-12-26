# OSF Open Editor

Preview, apply and undo edits to a local copy of OSF project, registration or preprint metadata before you make them on OSF. Never changes OSF itself.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install osf-open-editor@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. It uses one small Python script, needs Python 3.10 or newer and works offline. No OSF account is needed. Start a new session after installing.

## Try it

> Preview a clearer title and description for this OSF project before I change it.

> Show me with a sample project how editing and undo work.

> Undo the last change to my draft.

## How it works

Claude keeps your metadata in a file, shows every before and after value, applies a change only after you approve it, and can undo each step. You finish with a list of edits to make on OSF.

## Limits

It edits a practice copy only. You make the final change on OSF yourself. Registrations are mostly frozen there, and projects become read-only on [February 19, 2027](https://www.cos.io/osf-changes).

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| A draft can't be opened | Put the file in the folder where Claude is working, or attach it again. |
| A change is not applied | Claude applies only the changes that you approve. Ask it to show the draft again. |
| The change is not on OSF | It never is: the plugin edits a practice copy. Make the change on OSF yourself. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

The script never connects to the internet. Keep credentials, private links and unpublished manuscripts out of the files. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
