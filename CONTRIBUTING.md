# Working on Civora

1. Open an issue first. Give the requirement ID it relates to.
2. Branch from `main`: `feature/<issue>-short-name` or `fix/<issue>-short-name`.
3. Keep commits small and describe what changed, for example
   `Reject status changes on resolved complaints (#12)`.
4. Run `python -m pytest` before pushing.
5. Open a pull request, link the issue, wait for the checks to pass, then merge.
6. Never commit `.env`, passwords or connection strings.
