# Security policy

This repo is documentation, example policies, and a small Python package. It holds no secrets and runs no services.

## Reporting a problem

If you find something here that would weaken a reader's security if they followed it (a guard that lets an internal address through, a sanitizer that renders an external image, a control that is wrong), open an issue. If you think it should not be public until fixed, use GitHub private vulnerability reporting on this repository (Security tab, "Report a vulnerability").

Include the file, the control ID or function name, what is wrong, and a test case if you have one.

## Using the package

`llmguardref` is reference code. Read it before you use it, keep the tests, and adapt it to your stack. It is one layer. It does not replace authorization in your APIs, a sandbox for code execution, or a CSP in your UI.

## Scope

Reports about model providers, LLM frameworks, or other third party products go to those vendors. Reports about systems you do not own are out of scope.
