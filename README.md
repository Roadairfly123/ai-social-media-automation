# AI Social Media Automation

Production-oriented Python automation that creates one branded promotional post per day with Google Gemini (or optional Cloudflare Workers AI), stores its image in Cloudflare R2, and publishes it to a Facebook Page and an Instagram Professional account through the official Meta Graph API. No passwords or browser automation are used.

## What it does

1. Selects a deterministic content theme for the date.
2. Uses Gemini to write a locally SEO-friendly caption and generate a text-free square source image.
3. Crops the image to 1080×1080 and adds a Pillow-based brand panel, CTA, phone number, and optional logo.
4. Uploads the final JPEG to a public Cloudflare R2 URL.
5. Publishes the image to Facebook and Instagram through Meta Graph API.
6. Stores completion state in R2 so workflow reruns do not create duplicate posts.

HTTP calls retry transient failures and rate limits with exponential backoff. JSON logs are emitted to standard output for GitHub Actions.

## Safety model

- `DRY_RUN=true` generates the image and caption locally but does not touch R2 or Meta.
- `OFFLINE_DRY_RUN=true` also avoids Workers AI and generates a placeholder preview. This is useful for setup checks and tests.
- Production mode validates required credentials at startup.
- Secrets belong in GitHub Actions secrets, never in source files.
- The workflow has read-only repository permissions and a concurrency lock.

## Local setup

Requires Python 3.12 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env  # Windows
# cp .env.example .env  # macOS/Linux
```

Edit `.env`, leaving `DRY_RUN=true`. Customize `config/brand.json`. Add a transparent PNG at `assets/logo.png`; the overlay works without a logo if the file is absent.

For a credential-free preview:

```bash
set OFFLINE_DRY_RUN=true   # Windows Command Prompt
# export OFFLINE_DRY_RUN=true  # macOS/Linux
python main.py --dry-run
```

The preview is written to `output/post-YYYY-MM-DD.jpg`. For a real Gemini preview, set `OFFLINE_DRY_RUN=false`, add `GEMINI_API_KEY`, and keep `DRY_RUN=true`.

## Google Gemini setup

1. Open Google AI Studio and create a Gemini API key for a dedicated project.
2. Save it locally as `GEMINI_API_KEY`, or as an encrypted GitHub Actions secret with that exact name.
3. Set `AI_PROVIDER=gemini`.
4. Use `gemini-3.6-flash` for captions and `gemini-3.1-flash-image` for square promotional images, or replace the model variables when Google changes availability for your account.
5. Start with a manual dry run and review the image, local keywords, factual accuracy, CTA, phone number, website, and hashtags.

The caption prompt targets local discovery without keyword stuffing. It explicitly blocks unverifiable ranking, price, safety, availability, and service claims. Social captions are not a substitute for website technical SEO, structured data, or a Google Business Profile.

Run tests with:

```bash
pytest
```

## Optional Cloudflare Workers AI fallback

Set `AI_PROVIDER=cloudflare`, then:

1. Enable Workers AI in the Cloudflare dashboard.
2. Create an API token with permission to run Workers AI for the account.
3. Record the account ID and put both values in GitHub Actions secrets.
4. Set the image and text model repository variables. Models are configurable because Cloudflare's catalog changes.

The default model names in `.env.example` are starting points. Test the selected models in dry-run mode before enabling publishing. The implementation supports either a binary image response or a JSON/base64 image response.

## Cloudflare R2

1. Create an R2 bucket.
2. Create an R2 API token with object read/write access to only that bucket.
3. Enable a public custom domain for the bucket. A stable public URL is required because Meta fetches the image from the internet.
4. Set `R2_ENDPOINT_URL` to `https://ACCOUNT_ID.r2.cloudflarestorage.com`.
5. Set `R2_PUBLIC_BASE_URL` to the bucket's public custom-domain origin without a trailing slash.

Generated images use immutable date-based object keys. The private `automation/post-state.json` object records image URLs and platform IDs. If Facebook succeeds and Instagram fails, the next run resumes only Instagram instead of reposting to Facebook.

Do not put confidential data in this bucket or enable public directory listing.

## Meta prerequisites

- A Facebook Page.
- An Instagram Professional (Business or Creator) account connected to that Page.
- A Meta app with the required Facebook Login for Business/Graph API permissions.
- A long-lived Page access token suitable for unattended publishing.

Permissions commonly needed include `pages_manage_posts`, `pages_read_engagement`, `instagram_basic`, and `instagram_content_publish`; Meta may require app review and business verification depending on the app and account. Confirm the current requirements in Meta's official documentation before production use.

Set the Page ID, Instagram account ID, access token, and current supported Graph API version. Tokens expire or may be revoked, so establish an operational rotation reminder.

## GitHub Actions configuration

Repository **Settings → Secrets and variables → Actions**.

Create these encrypted **secrets**:

- `GEMINI_API_KEY`
- `CLOUDFLARE_ACCOUNT_ID`
- `CLOUDFLARE_API_TOKEN`
- `R2_ACCESS_KEY_ID`
- `R2_SECRET_ACCESS_KEY`
- `META_ACCESS_TOKEN`

Create these non-secret **variables**:

- `AI_PROVIDER` (use `gemini`)
- `GEMINI_TEXT_MODEL`, `GEMINI_IMAGE_MODEL`
- `BRAND_NAME`, `BUSINESS_TYPE`, `TARGET_LOCATION`, `TARGET_AUDIENCE`, `BRAND_TONE`
- `PRIMARY_COLOR`, `SECONDARY_COLOR`, `PHONE`, `WEBSITE`, `CALL_TO_ACTION`, `HASHTAGS`, `SEO_PRIMARY_KEYWORD`
- `CLOUDFLARE_IMAGE_MODEL`, `CLOUDFLARE_TEXT_MODEL`
- `R2_BUCKET_NAME`, `R2_PUBLIC_BASE_URL`, `R2_ENDPOINT_URL`
- `META_GRAPH_VERSION`, `META_FACEBOOK_PAGE_ID`, `META_INSTAGRAM_ACCOUNT_ID`

The schedule is `05:00 UTC`, which is `10:30 Asia/Kolkata`. GitHub scheduled workflows use UTC and can start a few minutes late. To choose another local time, convert it to UTC and edit `.github/workflows/daily-post.yml`.

### Safe rollout

1. Configure variables, the Gemini API secret, and brand assets.
2. Run **Actions → Daily promotional post → Run workflow** with `dry_run=true`.
3. Download and review the `social-post-preview` artifact and workflow logs.
4. Configure R2 and Meta secrets.
5. Run another manual dry run.
6. Run manually with `dry_run=false` and verify both platforms.
7. Leave the scheduled workflow enabled only after that verification.

Scheduled events publish by default. Disable the workflow in GitHub Actions until setup and manual verification are complete.

## Operations and troubleshooting

- **Duplicate skipped:** the R2 state already contains IDs for both platforms on that date. This is expected on reruns.
- **Facebook succeeded, Instagram failed:** rerun the workflow; state is saved after each successful platform.
- **Meta cannot fetch image:** verify the exact R2 URL is publicly accessible without authentication and returns `image/jpeg`.
- **Instagram container timeout:** rerun. A completed Facebook post will not be duplicated.
- **Token error:** replace the relevant GitHub secret; never print or commit the token.
- **Bad generation:** change `config/brand.json`, the model variables, or brand wording and validate in dry-run mode.
- **Emergency stop:** disable the workflow from its GitHub Actions page.

## Repository layout

```text
.github/workflows/daily-post.yml  Scheduled/manual workflow
assets/                           Optional logo
config/brand.json                 Themes and content guardrails
social_automation/                AI, storage, overlay, Meta, and pipeline modules
tests/                            Offline tests
main.py                           Command-line entry point
```

## Limitations

- R2 state prevents duplicates for this workflow, but it is not a distributed transaction. The narrow failure window after Meta accepts a post but before the state write succeeds can still require manual reconciliation.
- Platform permissions and supported Graph API versions change. Pin and periodically review `META_GRAPH_VERSION`.
- AI output requires human review during rollout. Guardrails reduce risk but cannot guarantee factual or brand-perfect output.
