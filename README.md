# TrailFinder: Blue-Green CI/CD with Selenium Visual Testing

A Jenkins pipeline that deploys a web app with **zero downtime** using the **blue-green** strategy.
**Selenium** tests every new version (functional + visual screenshot comparison) *before* users see it.
If anything fails, the pipeline **rolls back automatically**, so users never get the broken version.

The app itself is small on purpose (a hiking-trail finder built with Flask). The pipeline is the real project.

---

## Project status

| Part | Status |
|---|---|
| Flask app + 14 unit tests | ✅ Working and tested |
| Selenium functional tests (8) | ✅ Working, tested in real Chrome |
| Visual regression tests (screenshot diff) | ✅ Working, tested: caught a deliberate CSS change (9.78% of pixels) |
| Dockerfiles, blue-green scripts, Nginx switch | 📝 Written, not yet run end to end |
| Jenkinsfile + Jenkins setup | 📝 Written, not yet run end to end |

The first three rows can be run today without Docker (see below). The last two need Docker Desktop and are the next step.

## Try it without Docker (5 minutes)

In Git Bash, from the project folder. Start the app:

```bash
cd app && pip install -r requirements.txt -r requirements-dev.txt && python -m pytest -q tests && python -m flask --app app run --port 5000
```

That runs the unit tests and then serves the site at http://localhost:5000. Leave it running, open a **second** Git Bash window in the project folder, and run the Selenium tests (needs Chrome installed):

```bash
cd tests/e2e && pip install -r requirements.txt && BASE_URL=http://localhost:5000 python -m pytest -v test_functional.py
```

To see the visual test work: run `BASE_URL=http://localhost:5000 UPDATE_BASELINES=1 python -m pytest test_visual.py`, copy
`reports/visual/current/*.png` into `baselines/`, change `--primary` in `app/static/style.css`, and run
`BASE_URL=http://localhost:5000 python -m pytest test_visual.py`. It fails and writes red diff images to `reports/visual/diff/`.
(Delete those local baseline PNGs afterwards. Real baselines must come from the Docker Chrome.)

---

## How it works

```mermaid
flowchart LR
    dev[git push] --> gh[GitHub]
    gh -->|Jenkins polls| j[Jenkins]
    j --> ut[Unit tests]
    ut --> b[Build Docker image]
    b --> d[Deploy to IDLE colour]
    d --> s[Selenium: functional + visual]
    s -->|pass| sw[Switch Nginx to new colour]
    s -->|fail| rb[Rollback: remove new container]
    users((Users)) --> nginx[Nginx :8080]
    nginx --> live[Live colour: blue OR green]
```

There are always two slots for the app: **blue** and **green**. Only one gets user traffic at a time.

| Step | What happens | Tool |
|---|---|---|
| 1. Checkout | Jenkins downloads the latest code from GitHub | Jenkins, Git |
| 2. Unit tests | 14 fast tests of the Flask code (search, validation, 404s) | pytest in Docker |
| 3. Build | App packed into a Docker image tagged `1.0.<build number>` | Docker |
| 4. Deploy to idle | If **blue** is live, the new version starts on **green** (and the other way round). Users are still on the old version. | Docker, bash |
| 5. Selenium tests | Headless Chrome opens the **new** copy and checks: search, filters, detail page, form errors, form success. Then it screenshots 4 pages × 2 screen sizes and compares them with approved "baseline" images. | Selenium Grid, Pillow |
| 6. Switch traffic | Nginx is pointed at the new colour and reloaded. There is no downtime because nginx reloads gracefully. A final health check goes through nginx. | Nginx |
| ❌ Any failure | `rollback.sh` keeps users on the old colour and removes the broken container | Jenkins `post { failure }` |

The **old** version keeps running after a successful switch, so rolling back by hand takes one command.

---

## Tech stack

Jenkins (declarative pipeline) · Docker · Nginx · Selenium 4 (standalone Chrome) · Python / Flask · pytest · Pillow (image diff) · Bash

## Project structure

```
app/                 Flask app + unit tests + multi-stage Dockerfile (test / runtime)
nginx/               Reverse proxy image + `switch-color` script (the traffic switch)
tests/e2e/           Selenium tests
  test_functional.py   user journeys (search, filter, details, feedback form)
  test_visual.py       screenshot comparison, desktop + mobile
  visual_compare.py    pixel diff + HTML report
  baselines/           approved screenshots (you generate these once)
scripts/             One script per pipeline step (Jenkins calls these)
jenkins/             Jenkins image with Docker CLI + docker-compose to run it
Jenkinsfile          The pipeline
```

---

## Setup (Windows, about 30 minutes)

### 1. Install
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (start it and wait until it says "running")
- Git for Windows (includes **Git Bash**, used for the scripts)

### 2. Push this project to GitHub
Create an empty **public** repo on GitHub (for example `bluegreen-cicd`), then in Git Bash inside this folder:

```bash
git init -b main && git add . && git commit -m "Initial commit" && git remote add origin https://github.com/<you>/bluegreen-cicd.git && git push -u origin main
```

### 3. Start Jenkins

```bash
docker compose -f jenkins/docker-compose.yml up -d --build
```

Open http://localhost:8081. Get the unlock password:

```bash
docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Choose **"Install suggested plugins"** and create your admin user.

### 4. Create the pipeline job
1. **New Item** → name `trailfinder` → **Pipeline** → OK
2. Scroll to **Pipeline** → Definition: **Pipeline script from SCM**
3. SCM: **Git** → Repository URL: your GitHub repo URL → Branch: `*/main` → Script Path: `Jenkinsfile`
4. Save → **Build Now**

The first build takes a few minutes because it downloads images. When it's green, open **http://localhost:8080**.
The footer shows the version and which colour (blue/green) is serving you.

### 5. Create the visual baselines (one time only)
On the first build the visual tests are **skipped** because there are no approved screenshots yet. Create them from the live site:

```bash
bash scripts/update-baselines.sh
```

```bash
git add tests/e2e/baselines && git commit -m "Add visual baselines" && git push
```

From now on every build is compared against these images.

> Screenshots must come from the Selenium **Docker** container (this script uses it), not your own Chrome,
> because fonts render slightly differently on each machine.

---

## Demo: show it working in an interview

**Scenario A: normal release (zero downtime).**
In `app/app.py`, change the thank-you message to `f'Thanks {request.form["name"].strip()}, we got your feedback!'`. Commit and push.
Jenkins picks it up within ~2 minutes. Refresh http://localhost:8080 during the build: the site never goes down,
and at the end the footer colour flips (blue → green) and the version number goes up.

> **Changing how a page looks on purpose?** The visual test will (correctly) fail, because the page no longer matches the baseline.
> To approve it: open the failed build's **Artifacts → reports/ui/visual/**, check the new screenshots in `current/`,
> copy them into `tests/e2e/baselines/`, and push again. The next build passes. This is the same "snapshot approval"
> flow real teams use.

**Scenario B: functional bug caught.**
In `app/app.py`, break search:
```python
haystack = f'{trail["name"]}'.lower()   # was: name + region + description
```
Push. Unit tests fail → the build stops before deploying. Users are untouched.

**Scenario C: bug that only a browser catches → automatic rollback.** ⭐ the best one to show
In `app/templates/index.html`, change the button's `data-testid="search-button"` to `data-testid="search-btn"`
(this is like a front-end refactor that breaks the page). Unit tests pass, the image builds, and it deploys to the idle colour.
**Selenium fails**, and Jenkins runs the rollback. http://localhost:8080 still serves the old version the whole time.

**Scenario D: visual bug caught.**
In `app/static/style.css` change `--primary: #2f6b4f;` to `--primary: #b0306a;`. Everything *works*, but Selenium sees
~10% of pixels changed → rollback. Open the build's **Artifacts → reports/ui/visual/index.html** to see
baseline / new / diff (changed pixels in red) side by side.

---

## Useful commands (Git Bash)

```bash
bash scripts/status.sh
```
Shows which colour is live and the version on each.

```bash
bash scripts/local-deploy.sh
```
Runs the whole pipeline without Jenkins (good for testing).

```bash
docker exec bg-nginx switch-color blue
```
Manual instant rollback: points traffic back to the other colour (if it's still running).

```bash
docker rm -f bg-nginx bg-app-blue bg-app-green bg-selenium
```
Stops the app completely (the next build starts fresh on blue).

---

## Resume

**Blue-Green CI/CD Pipeline with Automated UI & Visual Testing**
*Jenkins, Docker, Nginx, Selenium, Python, Bash*
- Built a Jenkins declarative pipeline that tests, containerises and deploys a Flask web app using a
  **blue-green strategy**, giving **zero-downtime releases** through Nginx traffic switching.
- Automated **Selenium** functional tests and **visual regression tests** (pixel-diff screenshots across desktop and mobile)
  that run against the new version before it gets user traffic.
- Implemented **automatic rollback**: a failed unit, UI or visual check keeps users on the last good version
  and publishes an HTML diff report as a build artifact.

## Interview questions to prepare

- **Why blue-green instead of just restarting the container?** A restart causes downtime, and a bad version goes straight to users. Blue-green tests the new version while the old one serves traffic, and switching back is instant.
- **Why test the idle colour directly instead of through Nginx?** So the tests hit the *new* version before any user does. `test_health_endpoint_is_the_expected_color` checks the tests really are hitting the right colour.
- **How do visual tests avoid false failures?** They use a pinned Chrome image (same fonts every time), hide dynamic parts (`data-visual-ignore`), turn off animations, and allow 0.1% pixel noise.
- **What about the database in blue-green?** Both colours share one database, so schema changes must be backward compatible (expand, then contract). This app has no DB, but it's a common follow-up question.
- **What would you add next?** A GitHub webhook via ngrok, Slack notifications, a Trivy image security scan stage, and deploying to a cloud VM.
