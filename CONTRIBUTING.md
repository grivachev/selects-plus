# Contributing

Thanks for wanting to help! There are three ways, from easiest to most involved.

## 1. Report a bug or suggest a feature
Go to the **Issues** tab → **New issue** → choose **Bug report** or **Feature request**, and fill in the form. For bugs, please include your macOS version, your Selects version (`selects --version`) and what you expected to happen.

## 2. Ask or discuss
Use the **Discussions** tab for questions, ideas you'd like to talk through, or to show how you use it.

## 3. Change the code (pull request)
1. Click **Fork** (top-right) to get your own copy on GitHub.
2. Download your fork:
   ```bash
   git clone https://github.com/YOUR-NAME/selects-plus.git
   ```
   Then make your change.
3. Test it. Run `./install.sh`, open Selects, and check the Timeline, the stars and Space.
4. Save and upload the change:
   ```bash
   git add -A && git commit -m "What you changed" && git push
   ```
5. On GitHub, open your fork and click **Contribute → Open pull request**. Describe what you changed and why.

Small, focused changes are easiest to review. Please keep the [rules in HOW_IT_WORKS](docs/HOW_IT_WORKS.md#rules-the-code-follows): never write to Selects' database directly, never modify original photos, and keep everything local.
