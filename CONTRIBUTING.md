# Contributing to GAF

Thank you for helping improve the Governed Agent Framework.

## Ways to help

- **Challenge a control.** If a requirement is wrong, unclear or impossible to build, open an issue and explain why.
- **Add an example.** Real (anonymised) examples of a control in practice make the framework easier to apply.
- **Improve a Verify test.** Tests should be concrete enough that two teams would get the same result.
- **Fix a mapping.** If a mapping to OWASP, NIST or CSA guidance is inaccurate, tell us and cite the source text.
- **Improve the test harness.** Find a way to fool a drill, and add a test that shows it.

## Guidelines

- Keep requirements testable. Prefer "MUST deny" over "should consider".
- Cite sources for mappings, with section or page where possible.
- Do not include confidential details about employers or clients.
- Vendor-neutral only: do not promote products.
- For code, use only the Python standard library, and run `python -m unittest discover tests` in the `harness` folder before you open a pull request.

## Process

1. Open an issue describing the change.
2. For small fixes, open a pull request directly.
3. Changes are recorded in the version history.
