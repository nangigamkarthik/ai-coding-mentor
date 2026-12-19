# Run CodeMentor AI

## Local stack

Copy `.env.example` to `.env`, then run `docker compose up --build -d`. Open [the dashboard](http://localhost:3000), register, and create a project. Submit a file containing an unused import. The API returns a review ID. The worker claims the PostgreSQL record, stores the results, and updates learning progress in the same transaction. The dashboard polls until the review finishes.

A development API started directly with `uvicorn apps.api.app.main:app` uses in-memory storage and FastAPI background tasks. Docker Compose enables account isolation and PostgreSQL. Review workers can be scaled with `docker compose up -d --scale worker=2`. A worker that crashes leaves a lease that another worker can reclaim.

Choose a provider in `.env`. With the selected provider's key empty, static analyzers and local mentoring work offline. With a key, reviews send submitted source and analysis evidence to that provider.

- For Gemini, set `AI_PROVIDER=gemini` and `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey). Reviews use Gemini 3.5 Flash-Lite and retrieval uses Gemini Embedding 2.
- For OpenAI, set `AI_PROVIDER=openai` (the default) and `OPENAI_API_KEY`. Use `REVIEW_MODEL` to select the OpenAI chat model.

After changing providers, run `docker compose up -d --build --wait api worker`, then `docker compose exec -T api python -m ai.rag.ingestion.index`. Each provider uses a separate Qdrant collection. Mentor hints fall back to bundled passages when retrieval is unavailable.

## Review results

Findings backed by a scanner rule or AST issue carry the evidence, file, line, severity, and confidence. An in-range model suggestion that quotes the submitted lines can be marked uncertain. The public findings endpoint excludes rejected claims. Scores start at 100 per dimension. Confirmed issues deduct 0, 3, 8, 16, or 30 points for informational through critical severity. A dimension score measures deductions from the evidence collected for that file. It is not a coverage estimate. The review response includes disagreements and per-specialist outcomes.

The mentor route is `GET /api/v1/mentor/{review_id}/{finding_id}?hint_level=1`. Levels 1–4 cover concept, location, change strategy, and worked guidance. `GET /api/v1/mentor/progress` returns counts of reviews containing each confirmed concept for the signed-in account.

## Automatic GitHub reviews

The CodeMentor review workflow starts when GitHub requests PR checks. It runs the default branch's reviewer, reads changed Python files as text, and uses the job token to comment on verified findings on added lines. It runs independently of the web host. Static checks work by default. Setting the repository Actions secret `GEMINI_API_KEY` also sends eligible Python files to Gemini.

## Free Render deployment

Deploy the repository's `render.yaml` as a Render Blueprint. The free web service serves the exported dashboard and runs migrations, the API and a review worker in one process. Set `GEMINI_API_KEY` in Render for model reviews, or leave it empty for static checks. The service uses bundled mentor passages. The free PostgreSQL instance expires after 30 days. Export important data before expiry. See [Render free service limits](https://render.com/docs/free).

## Optional GitHub App webhook

Create a GitHub App with read access to contents and read/write access to pull requests. Subscribe to pull request events, configure its webhook secret, and set the webhook URL to your host's `/api/v1/github/webhook`. Install the app only on repositories intended for review. Configure `GITHUB_APP_ID`, `GITHUB_PRIVATE_KEY`, and `GITHUB_WEBHOOK_SECRET` in the deployment environment.

The service checks the webhook signature and stores a job per repository, PR, and head commit. It fetches Python blobs at the reported revision, reviews up to 30 eligible files, and posts up to 30 confirmed findings on added lines. A newer head invalidates the pending comment batch. Failed deliveries in the database worker retry up to three attempts. Only enable model-backed PR reviews for repositories whose code may be sent to the selected provider.

## Isolated test execution

Build the independent test image with `docker build -t codementor-sandbox:local sandbox`. Run `python -m sandbox.runner source.py test_source.py` on a Linux-container Docker host. Test files import the submitted module as `submission`. The runner stages only these two files, disables networking, and limits memory, CPU, process count, writable space, output, and elapsed time. Exit code 124 indicates timeout. The API and review worker have no Docker socket or command-execution endpoint.

## Evaluation

Run `python -m ai.evaluation.benchmark` for the static baseline. Run `python -m ai.evaluation.benchmark --model MODEL` with a configured API key to evaluate model-assisted review. The 56 fixtures each ask whether one labeled rule is present. Reports include the exact fixture and prompt hashes, model name, true/false positive/negative counts, precision, recall, false-positive rate, and unsupported model claim rate. The last metric is undefined when the run contains zero model claims. These small synthetic cases measure regression behavior on seven rules.

## AWS deployment

The production workflow targets one Ubuntu EC2 host running Compose and Caddy with TLS. PostgreSQL, Redis, Qdrant, and Caddy use host volumes. This is a single-host deployment. Plan backups, restore testing, and host replacement before storing important production data. EC2, EBS, the public IP, DNS, storage, and model usage can incur charges.

The workflow expects an AWS account, an existing **public subnet** with an internet gateway, a Route 53 hosted zone, an S3 Terraform state bucket, and a GitHub OIDC deployment role. Restrict the role trust to the repository's production environment. Configure a production environment in GitHub with the following variables:

| Variable | Value |
| --- | --- |
| AWS_REGION, DEPLOY_ROLE_ARN | Target region and OIDC role |
| TF_STATE_BUCKET | Private, versioned Terraform state bucket |
| SUBNET_ID, ROUTE53_ZONE_ID, SITE_DOMAIN | Public subnet, hosted zone, and application hostname |
| CONFIGURATION_SECRET_ARN | Secrets Manager JSON secret in the target region |

The secret must contain a random SECRET_KEY of at least 32 characters and a random POSTGRES_PASSWORD of at least 24 URL-safe characters. Optional fields are AI_PROVIDER, GEMINI_API_KEY, OPENAI_API_KEY, REVIEW_MODEL, GITHUB_APP_ID, GITHUB_PRIVATE_KEY and GITHUB_WEBHOOK_SECRET. The host reads the secret through its instance profile. Protect changes to the production workflow and require deployment approval in the GitHub environment.

Run the **Deploy CodeMentor to AWS** workflow from the default branch after configuring the account. It verifies the revision, provisions the host, uploads a Git archive, starts the release through Systems Manager, and checks the HTTPS health endpoint. Re-run a previously verified deployment revision to restore application code only after checking migration compatibility. Reusing the same host and Compose project preserves its data volumes.
