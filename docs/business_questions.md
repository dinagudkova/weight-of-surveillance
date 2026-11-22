# Business questions

## Main question

**How much does a user's consent decision change what a website loads, and who benefits from it?**

## For users: the cost of consent

1. **What does clicking "Accept all" cost the user in data, device resources and load time?**
   Tracking bytes and requests within the 30-second window, script execution time, and the share of tracking in total page weight, before and after consent.
2. **How many companies receive data about a visit after accepting, and how much of it is identity syncing?**
   Number of unique companies per site and the share of ID-syncing requests.
3. **Does "Reject all" actually stop tracking?**
   Tracking after a verified reject, by type: advertising, analytics, identity. Sites where identity syncing or analytics remain after rejecting are reported separately.

## For publishers and website owners

4. **Which types of websites carry the heaviest tracking load, and how big is the gap between categories?**
   News, portals and weather vs. e-commerce, government and health sites. This is the central comparison of the study.
5. **How concentrated is the tracking market: which companies are present on most sites and account for most of the data?**
   Reach and data volume by company: Google vs. the rest, and the role of ad exchanges and identity providers.
6. **How much does the consent banner itself weigh, and which consent platforms dominate the German market?**
   Bytes in the consent category and the distribution of consent management platforms (Sourcepoint, OneTrust, Usercentrics, consentmanager, etc.).

## For regulators and consumer protection

7. **How common is "pay or okay", and does it hide the reject option or remove it entirely?**
   Two groups: reject is available only in the settings, or there is no reject without a subscription.
8. **How often does tracking start before the user makes any choice?**
   Tracker cookies and advertising or identity requests before any interaction, with a list of candidates for manual verification. Framed as indicators, not violations.

## Methodological question

9. **How much of tracking is visible from the browser at all?**
   Share of sites that block the crawler, and examples of server-side tracking. This is the limit of what can be measured from the outside.

## Where each question is answered

| Question | Tableau story | Numbers |
|---|---|---|
| 1 Cost of "Accept all" | steps 2, 3 and 7 | results: consent effect, first seconds, share of tracking, bytes and script time |
| 2 Companies and identity syncing | step 6 | results: companies. The share of ID-syncing requests is not reported; only sites with identity requests are counted |
| 3 Does "Reject all" stop tracking | step 4 | results: statistics (Reject vs no choice), manual checks |
| 4 Differences between groups | steps 2 and 8 | results: consent effect by group |
| 5 Market concentration | step 6 | results: companies (reach by sites). Data volume by company is not reported |
| 6 Consent platforms | step 5 | results: consent platforms. The weight of the banner is in `mart_cmp_market.median_consent_bytes`, not reported |
| 7 "Pay or okay" | step 5 | results: paid option, reject options |
| 8 Tracking before a choice | step 1 | results: before any choice, Google consent signals |
| 9 What is visible from the browser | not in the story | methodology, section 11 |

## Out of scope

- **Legality** of specific practices: this is for lawyers and data protection authorities; the data only shows indicators.
- **What happens to the data on the servers** after it is sent.
- **Logged-in users and inner pages**: only home pages are measured, without logging in.
- **Publisher revenue**: there is no data on how much consent earns publishers.
