# QJ League calendar investigation

The source is the Russian-language Freedom QJ League calendar. On December 1, 2026, the public web snapshot showed the main navigation, including the calendar and documents, but returned no match rows. This is consistent with client-side rendering. It cannot establish which requests deliver the rows or how the calendar updates. An official league news item confirms that the calendar section includes Freedom QJ League B. [Calendar](https://qjl.kz/ru/calendar) · [League B calendar announcement](https://qjl.kz/ru/news/the-freedom-qj-league-b-calendar-is-now-available-on-the-website)

## Observations and access conditions

| Question | Result |
|---|---|
| Live Chromium inspection | Blocked. The dependency download could not resolve its host. The installed Chrome process exited with status 134 and returned an empty DOM dump. |
| Local website access | curl failed to resolve qjl.kz. This establishes a session-side access problem. |
| Client-side requests, row markup and final scores | Unverified. The remote snapshot showed the shell, and a browser trace could not be obtained. |
| Tournament filters and additional tournaments | The league identifies League B in the calendar. Control behavior and available rows remain unverified. |
| Season filters and pagination | Unverified. |
| Published collection and redistribution conditions | The calendar footer links to cookie and privacy pages. Both snapshots returned an undefined body. The robots file was inaccessible to the web reader. No explicit permission or prohibition covering automated collection and redistribution of these team-level results was located in the material reviewed. Redistribution permission remains unresolved. |

[Cookie page](https://qjl.kz/ru/cookies) · [Privacy page](https://qjl.kz/ru/privacy-policy) · [Robots file](https://qjl.kz/robots.txt)

## Browser investigation and collection profile

Run the following from the repository after installing the requirements and Chromium.

```sh
python -m src.scraper --inspect --headed
```

The program opens the calendar, logs navigation and fetch or XHR response status and path, and pauses in the browser inspector. Use the public UI to switch one season and tournament at a time. Compare visible round, date, team, score and status elements before and after each action. In DevTools, check whether the initial document contains rows and whether filter actions cause fetch requests. The scraper reads the rendered DOM. Observe whether the result set grows, changes page or is displayed at once. Compare completed and upcoming rows and verify whether a stable source match ID is available. Record the actual season and tournament coverage, and check the site rules before collection. Stop at an access restriction or CAPTCHA.

The scraper reads the verified profile at `qjl_ui.json` or the path specified by `QJL_UI_PROFILE`. Only selectors confirmed against the actual UI belong here. The profile is absent because the inspection was blocked.

| Profile key | Meaning |
|---|---|
| `row` | Playwright selector for each rendered match row or card |
| `fields` | Mapping of field names to objects with `selector`, optional `attribute` and optional boolean `optional`. Each locator is relative to a row. |
| Required field mappings | `match_date`, `home_team`, `away_team`, `home_score`, `away_score`, `match_status` |
| Optional field mappings | `match_id`, `round`, `season`, `tournament`. Verify that dates use ISO date or DD.MM.YYYY and that score selectors select the individual integers. |
| `completed_labels` | Exact observed terminal status labels after stripping surrounding whitespace |
| `views` | Ordered selection objects with a descriptive `name`, a visible `ready` locator for the requested filter state, observed `season` and `tournament` if constant per view, and optional ordered `actions` |
| `actions` | Objects with a `selector` to click, or `option` for a native select label. An optional `ready` selector waits for the expected result of the action. |
| `pagination` | Omit for a single page. For `next`, set `selector` for the next button and `page_marker` for the changing page indicator. For `append`, set `selector` for load more. For `scroll`, set `end_marker` for the visible terminal marker. |
| `max_pages_per_view` | Upper bound on pages or expansions per selected view. Default 30. |
| `ids_scoped_to_view` | Set to true only if the source reuses an identifier across tournament or season views. |

Use the source's own terminology. For example, get the season from the selected season label or the match element. If a completed state is represented by a data attribute, target that attribute and record its observed completed value. Inspect how any unusual status, such as cancellation or a penalty shootout, is shown before treating its scores as comparable.

Use one browser page. The scraper waits for elements and adds a one-second pause between filter and page steps. Scheduled runs are daily. The output contains team-level fields. Check sharing conditions before adding the JSON, CSV or database to Git.

## Follow-up from the team

A team member reported that matches are visible in the calendar in their Chrome session. The project shell continued to report a DNS error for qjl.kz. The official tournament page separately shows scored matches with dates and rounds. The 2026 flagship competition lists 12 teams and 22 played matches per team, implying 132 fixtures if each match is counted once. That figure is an inference for one competition and cannot satisfy the 200-record requirement. Inspect additional calendar views before collection. [Official tournament page](https://qjl.kz/ru/tournaments)

If the project shell still cannot reach the calendar, use Chrome on the Mac to share the relevant DOM. Right-click a visible match score, select **Inspect**, and in **Elements** select the parent containing the match list and filters. Use **Copy → Copy outerHTML** and save it as a text or HTML file. Share only that calendar section. Repeat after changing the tournament or season if the controls or rows change. This preserves selectors for analysis without requiring a HAR, cookies or site storage. Final acceptance still requires a live Playwright run.

The supplied `calendar.html` confirms that the observed view renders 132 completed rows across all 22 rounds. Each row has `.game-row--completed`, two `.game-row__club_name` elements, a combined score, a tournament and season label, and a match link carrying a numeric ID. Round and date come from ancestor headings. The tournament multiselect is closed in this snapshot. Its option selectors and live behavior remain unverified. The initial calendar view is now supported through these DOM selectors in the default scraper.
