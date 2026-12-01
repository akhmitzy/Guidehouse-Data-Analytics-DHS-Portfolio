# Publishing this repository to GitHub

## 1. Personalise (5 minutes)
Search the repo for these placeholders and replace them:

| Placeholder | Where |
| --- | --- |
| `akhmitzy` | README.md, profile/README.md |
| `[Your Name]`, `YOUR NAME` | README.md, LICENSE, profile/README.md, docs/white-paper.md, docs/rfi-response-sample.md |
| `YOUR-PROFILE`, `you@example.com` | README.md, profile/README.md |
| "Relevant experience" bullets | docs/rfi-response-sample.md, section 5 |

```bash
grep -rn "akhmitzy\|Your Name\|YOUR NAME\|YOUR-PROFILE\|you@example.com" .
```

## 2. Create the repo and push
On github.com: **New repository** > name `Guidehouse-Data-Analytics-DHS-Portfolio` > Public >
do **not** add a README (this repo already has one). Then:

```bash
cd Guidehouse-Data-Analytics-DHS-Portfolio
git init
git add .
git commit -m "Initial commit: pipelines, data quality layer, Power BI assets, docs"
git branch -M main
git remote add origin https://github.com/akhmitzy/Guidehouse-Data-Analytics-DHS-Portfolio.git
git push -u origin main
```

The CI badge turns green after the first Actions run (about 2 minutes).

## 3. Profile README
Create a second public repo named exactly like your username, add `profile/README.md`
as its `README.md`, and push. It then appears at the top of your GitHub profile.

## 4. Repo settings that make a difference
- **About** (gear icon on the repo page): description *"Public DHS data -> Python ETL ->
  Power BI. FEMA obligations, TSA workload forecast, DHS budget execution."* Add topics:
  `power-bi`, `python`, `etl`, `data-quality`, `forecasting`, `public-sector`, `fema`, `tsa`.
- **Pin** the repo on your profile.

## 5. Before you share the link
- [ ] Run `hma fema`, `hma budget` and `hma tsa` on real data
- [ ] Build the 3 `.pbix` files, save them to `powerbi/` and add screenshots to `docs/assets/`
- [ ] Replace the "Findings" placeholders in README.md with your measured numbers
- [ ] Record a 3-minute video per project and link it in the README
- [ ] Confirm `data/` and `.env` are **not** committed (`git status`)
