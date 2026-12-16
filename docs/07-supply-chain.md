# Model and dependency supply chain

Controls: LLM-36 to LLM-40.

Model files are code until proven otherwise. LLM frameworks are young dependencies with a lot of surface. Apply the supply chain discipline you already use for containers and packages.

## Inventory

Keep a model inventory (LLM-36), the AI equivalent of an SBOM:

| Field | Example |
| --- | --- |
| Model | text-embedding model, chat model, reranker |
| Version or hash | pinned version string or SHA-256 of weights |
| Source | provider API, internal registry, public hub mirror |
| License | as published |
| Hosting | provider region or internal cluster |
| Used by | features and services |

Production config pins versions. No floating aliases like `latest`. When a provider retires a model, the inventory tells you what breaks.

## Weight formats

Pickle runs code when you load it (LLM-37). PyTorch `.bin`, `.pt`, `.pth`, and `.pkl` files are pickle based. Rules:

- Load third party weights in safetensors, GGUF, or ONNX.
- If you must load pickle based weights, use `torch.load(path, weights_only=True)`, scan the file with a pickle scanner, and do the first load in an isolated environment.
- Add a lint rule that flags `torch.load` without `weights_only=True`, `pickle.load`, and `joblib.load` on downloaded files.

The same applies to anything else that unpickles: some vector store snapshot formats, cached datasets, and old sklearn models.

## Provenance and integrity

Pull from approved publishers only. Pin by commit or content hash and record it in the inventory (LLM-38). Mirror approved models into your artifact store and deploy from there. The deploy job verifies the hash and fails on mismatch. Watch for typosquatted repos with names one character off from popular models.

## Framework dependencies

Pin with hashes, scan in CI, and subscribe to advisories for the orchestration framework, vector store client, document parsers, and inference server (LLM-39). Specific things to ban:

- `trust_remote_code=True` for any model outside your own reviewed repos. It runs Python from the model repository.
- Framework features that execute model generated code in process, such as older "Python REPL" or "LLM math" style chains.
- Document loaders that fetch URLs found inside documents without the SSRF guard.

## Model changes are releases

Changing the model or provider changes behavior you depend on: tool call format, refusal patterns, how easily it follows injected instructions (LLM-40). Run the security regression suite (LLM-49) and functional evals on the candidate, compare against the current model, and switch traffic only after review. Model config changes go through code review like any other change.

## Review questions

- Can you list every model in production with its hash or pinned version?
- Is there any `torch.load` or `pickle.load` on a file you did not create?
- Who approved the last model change, and where are the regression results?
