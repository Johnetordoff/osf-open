# Editor & Publisher for Internet Archive for Claude

Prepare research files and metadata for an Internet Archive deposit, with a file inventory and SHA-256 checksums. You do the upload yourself.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install editor-publisher-for-internet-archive@osf-open-plugins
```

It uses one small Python script, needs Python 3.10 or newer and works offline. No Archive.org account is needed until you upload. Start a new session after installing.

## Try it

> Prepare these three files for an Internet Archive deposit and show me the public metadata.

> Make a snapshot of this dataset with a checksum for every file.

> Check my deposit against the manifest you made.

## How it works

Claude copies the files you choose into a new folder, writes the metadata record and a checksum manifest, and lists any missing required field. After you upload, it can compare the public copy with the manifest.

## Limits

It never uploads, edits or deletes anything on archive.org. Up to 20 files, 16 MiB each and 64 MiB in total.

## Privacy

The script never connects to the internet. You decide what becomes public when you upload. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
