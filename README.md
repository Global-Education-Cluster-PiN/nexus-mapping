# Nexus Mapping Tool – public dashboard

Global Education Cluster · developed with ISEEC partners (UNESCO, UNHCR, INEE, GPE)

This repository publishes the Nexus Mapping Tool as a public web page and refreshes it
automatically every Monday from the master Excel on Box.

```
Excel on Box  ──(every Monday, GitHub Actions)──▶  data.json  ──▶  index.html (GitHub Pages)  ──▶  iframe on educationcluster.net
```

| File | What it is |
|---|---|
| `index.html` | The dashboard page (GEC branding). Loads `data.json`. |
| `data.json` | The data the page shows. Rebuilt automatically – do not edit by hand. |
| `scripts/build_data.py` | Downloads the Excel from Box and writes `data.json`. |
| `.github/workflows/refresh.yml` | The weekly schedule. |

**What is public and what is not.** On the GitHub free plan the repository itself is public,
so anyone can see these files. The Excel file is never stored here, and the Box link is kept
as an encrypted *secret* that nobody can read, even in a public repository.
`data.json` contains exactly what the dashboard shows, and contact names/emails are **left out**
by default.

---

## One-time setup (about 20 minutes, no coding)

### 1. Create the GitHub account and organisation
1. Sign up at <https://github.com> with your work email.
2. Recommended: create a free **organisation** (top-right **+** › *New organization* › *Free*),
   e.g. `global-education-cluster`, and add a colleague as a second owner.
   The site address will then be `https://global-education-cluster.github.io/nexus-mapping/`.

### 2. Create the repository
1. **+** › *New repository*. Owner: your organisation. Name: `nexus-mapping`.
2. Choose **Public** (needed for free GitHub Pages). Tick *Add a README file*. **Create repository**.

### 3. Upload the files
1. In the repository click **Add file › Upload files**.
2. Drag in `index.html`, `data.json`, `requirements.txt`, `README.md` and the `scripts` folder.
   Click **Commit changes**.
3. The workflow file must sit in a hidden folder, so create it by hand:
   **Add file › Create new file**, type the name
   `.github/workflows/refresh.yml` (typing the `/` creates the folders),
   paste the content of `refresh_COPY_FOR_STEP_3.yml` from this package (open it in Notepad), **Commit changes**. Do not upload the COPY file itself.

### 4. Get the Box direct download link
1. In Box, open the Excel › **Share** › set access to **People with the link** (view/download).
2. Open **Link settings** and copy the **Direct link** – it looks like
   `https://educationcluster.app.box.com/shared/static/xxxxxxxx.xlsx`.
   If you do not see *Direct link*, your Box admin has disabled it: ask them to enable direct links
   for this file, or see “If Box direct links are not allowed” below.

### 5. Store the Box link as a secret
Repository › **Settings › Secrets and variables › Actions › New repository secret**
- Name: `BOX_URL`
- Secret: the direct link from step 4 › **Add secret**.

### 6. Allow the workflow to save updates
**Settings › Actions › General** › *Workflow permissions* › select **Read and write permissions** › **Save**.

### 7. Turn on the website
**Settings › Pages** › *Source*: **Deploy from a branch** › Branch: **main**, folder **/ (root)** › **Save**.
After 1–2 minutes the page shows your site address.

### 8. Test the refresh
**Actions** tab › *Weekly refresh from Box* › **Run workflow**.
- Green tick = it worked (“Nothing changed this week” is also a success).
- Red cross = open it to read the message; GitHub also emails you when a run fails.
  The dashboard keeps showing the last good data.

---

## Embed on educationcluster.net
Ask the web team to add this to the page (HTML / embed block):

```html
<iframe src="https://global-education-cluster.github.io/nexus-mapping/"
        title="Nexus Mapping Tool" loading="lazy"
        style="width:100%;height:1600px;border:0"></iframe>
```
Replace the address with your own site address from step 7.

## Day to day
- **Nothing to do.** Keep updating the Excel on Box as today; the page updates the next Monday.
- Need it sooner? **Actions › Weekly refresh from Box › Run workflow**.
- Keep the sheet name and the column order (A to AE) of the Excel unchanged. Adding new
  countries as new rows is fine.
- To show contacts publicly: in `refresh.yml` change `INCLUDE_CONTACTS: "no"` to `"yes"`.
- To change the day/time: edit the `cron` line in `refresh.yml` (times are UTC).

## If Box direct links are not allowed
Ask your Box admin for a **Box Platform app with Client Credentials Grant** (server-to-server).
Store its Client ID, Client Secret and Enterprise ID as secrets, and the download step in
`build_data.py` can be switched to the Box API (small change – ask for help).

## Keep the schedule alive
GitHub pauses scheduled workflows in public repositories after 60 days without any change in
the repository. Weekly data updates count as changes, but if the mapping is unchanged for two
months GitHub will email you – just click **Enable workflow** in the Actions tab, or run it once by hand.
