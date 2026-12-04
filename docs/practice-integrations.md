# Resume, job matching and coding integrations

Upload a text-based PDF or DOCX through the resume page. Each upload creates a private version. The parser reads up to 5 MiB, 30 PDF pages and 64,000 extracted characters. Scanned PDFs require OCR before upload. Section headings and canonical skill aliases produce a local report with source excerpts. Completeness counts five equally weighted signals. Resume wording can omit real experience, and material under unfamiliar section headings can need manual correction. Review each evidence quote before using the report.

Job matching accepts pasted text or PDF, DOCX and UTF-8 text uploads. It scores required skills twice as heavily as preferred skills. A normalized alias earns full credit, a related tool or sufficiently similar excerpt earns half, and a missing requirement earns zero. The report exposes each decision and excludes unrecognized requirements from its denominator. A document without recognized skills receives no numeric score. This measures coverage of the job document.

## Optional OpenAI processing

Set `OPENAI_API_KEY` through a secrets manager or ignored local environment file. The default generation model is `gpt-4.1-mini`; select a supported model with `OPENAI_MODEL`. Supplying `ai_assist=true` on resume upload requests structured classification of the resume. The service only retains new section entries when their text occurs verbatim in the document. Supplying `ai_review=true` on coding submission sends the problem and code for static review. Both use the Responses API with `store=false`. Without these request flags the local extractor and curated solution work independently. The institution must arrange appropriate consent and retention terms for external processing. [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

Set `ENABLE_SEMANTIC_MATCH=true` and pass `semantic=true` when creating a job match to request embeddings of skill names and source excerpts. Configure `OPENAI_EMBEDDING_MODEL` (default `text-embedding-3-small`) and `SEMANTIC_MATCH_THRESHOLD` (default 0.78). The threshold is a tunable starting value. Tune it using institution-reviewed examples. Provider errors fall back to local matching and the result records the provider used.

## Private file storage

The default local store uses `UPLOAD_DIR` or `./.data/uploads` and random keys. For persistent containers mount this path on a private volume or configure Azure. For Azure, supply `STORAGE_BACKEND=azure`, `AZURE_STORAGE_ACCOUNT_URL` and `AZURE_STORAGE_CONTAINER` (default `resumes`). Create a private container in an existing storage account, authorize the API's managed identity with **Storage Blob Data Contributor** at container scope and configure network access from the API. The adapter uses DefaultAzureCredential. Keep the API and blob container private as required by the institution. Configure independent database and object-storage backup and retention policies. [Azure blob upload documentation](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-upload-python)

## Sandboxed coding runner

Connect a separately operated, patched Judge0-compatible service with its own isolated worker hosts. Keep these workers apart from the application, database, storage credentials and cloud metadata services. Disable network access for submitted programs at the service and network layers. Configure the service to enforce CPU, memory, output, process and wall-time limits. Confirm in deployment that user submissions execute with the sandbox enabled and no host filesystem mounts. Runner infrastructure and its configuration determine the actual isolation guarantees.

Set `JUDGE0_URL` to the trusted service base URL, using HTTPS across networks. Optionally configure `JUDGE0_TOKEN` for its X-Auth-Token header. Use the service's language list to set `JUDGE0_PYTHON_ID`, `JUDGE0_JAVA_ID` and `JUDGE0_CPP_ID`. Defaults 71, 62 and 54 correspond to the standard Judge0 CE language catalog. The API submits each original test case, polls the returned token, and reports only observed outcomes. Requests impose 2 CPU seconds, 5 wall seconds, 256 MiB memory and a 1 MiB file-size limit per case. Failed compilation, unavailable workers and polling deadlines have separate statuses. Without a configured endpoint the editor and exercises remain available and execution is disabled. [Judge0 CE API](https://ce.judge0.com/)

## Reproducible synthetic evaluation

From the repository root with API dependencies installed, run:

```sh
python scripts/evaluate_practice.py
PYTHONPATH=apps/api pytest tests/test_practice.py
```

The evaluation fixtures comprise eight short synthetic resume excerpts and eight labeled requirement pairs. On these fixtures, the literal keyword baseline gives micro F1 0.636, normalized extraction gives micro F1 1.000, and local requirement classification gives accuracy 0.750. The two missed matches describe a skill indirectly. Alias coverage and corpus size limit generalization. To measure semantic-assisted classification, pass `--semantic` after configuring the embedding provider. Its output reports the actual count evaluated and omits a score when the provider is unavailable. A representative institution-labeled holdout set is necessary for meaningful production estimates.
