# GitHub Publishing Checklist

This repository is already structured for public sharing. Before publishing, walk through this checklist.

## 1. Review metadata

Check these files first:

- `README.md`
- `README_zh-CN.md`
- `LICENSE`
- `SKILL.md`

Update names, authorship, and wording if you want the public release to reflect a specific lab, team, or personal identity.

## 2. Remove local-only files if needed

Before publishing, confirm you are not exposing:

- private input structures
- unpublished result images
- personal notes
- local credentials
- institution-only data

This template already excludes common generated outputs through `.gitignore`.

## 3. Initialize the Git repository

If you want a standard Git workflow:

```bash
git init
git add .
git commit -m "Initial public release"
```

## 4. Create the remote repository

Either:

- create a new repository on GitHub through the web UI and push manually
- or use `gh repo create` if GitHub CLI is installed

Example:

```bash
git remote add origin https://github.com/<your-account>/molecular-docking-skills.git
git branch -M main
git push -u origin main
```

## 5. Improve the public presentation

Recommended extras:

- add one or two example figures to the repository front page
- create a tagged release
- add screenshots in the README
- describe expected inputs and outputs clearly
- keep command examples copy-paste friendly

## 6. If you want it to stay Codex-compatible

Do not remove:

- `SKILL.md`
- `scripts/`
- `assets/`
- `references/`
- `agents/`

Those are the pieces that keep the repository usable both as a public toolkit and as a local `Codex skill`.

