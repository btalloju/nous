## Summary

<!-- What does this PR do? 1-3 bullet points -->

## Related Issue

Closes #

## Checklist

- [ ] Tests pass (`pytest tests/ --cov=app --cov-fail-under=70`)
- [ ] Coverage did not drop below 70%
- [ ] `ruff check app/ tests/` clean
- [ ] `mypy app/` clean
- [ ] Frontend: `npx tsc --noEmit && npm run lint` clean (if frontend changed)
- [ ] Docs updated (README / CONTRIBUTING) if adding a new feature or configuration option
- [ ] No breaking changes, OR breaking changes are documented above
