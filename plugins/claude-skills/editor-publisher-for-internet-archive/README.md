# Editor & Publisher for Internet Archive

Prepare research files and metadata for an Internet Archive deposit, with a file inventory and SHA-256 checksums. You do the upload yourself.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install editor-publisher-for-internet-archive@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. It uses one small Python script, needs Python 3.10 or newer and works offline. No Archive.org account is needed until you upload. Start a new session after installing.

## Try it

> Prepare these three files for an Internet Archive deposit and show me the public metadata.

> Make a snapshot of this dataset with a checksum for every file.

> Check my deposit against the manifest you made.

## How it works

Claude copies the files you choose into a new folder, writes the metadata record and a checksum manifest, and lists any missing required field. After you upload, it can compare the public copy with the manifest.

## Limits

It never uploads, edits or deletes anything on archive.org. Up to 20 files, 16 MiB each and 64 MiB in total.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| “over 16 MiB” or “over the 20 file limit” | Leave out large files or make more than one package. |
| “two files share a name” | Rename one of them. Capital letters do not make a difference. |
| The public copy does not match | Upload the listed files again on archive.org, then ask for the comparison once more. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

The script never connects to the internet. You decide what becomes public when you upload. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
