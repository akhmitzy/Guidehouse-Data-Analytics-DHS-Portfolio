# S2 - Analytics Request Intake (Power Apps)

A canvas app that replaces "can you pull a quick number?" emails with a structured request.
It asks for the things analysts usually chase afterwards: the decision the answer supports,
the audience and the real deadline. A Power BI page then shows volume, backlog and
turnaround time, which makes ad hoc work visible and easier to prioritize.

Build it with the free [Power Apps Developer Plan](https://learn.microsoft.com/power-apps/maker/developer-plan).
Export the finished app (**File > Save as > This computer**, `.msapp`) into this folder.

## Data source: SharePoint list `AnalyticsRequests`

| Column | Type | Notes |
| --- | --- | --- |
| Title | Single line | Short request name |
| Question | Multiple lines | What exactly should be answered? |
| DecisionSupported | Multiple lines | What will you decide with the answer? |
| Audience | Choice | Executive, Program office, Budget office, Field operations |
| Dataset | Choice | FEMA PA, TSA throughput, DHS budget, Other |
| Priority | Choice | Quick-turn (48h), Standard (1 week), Planned |
| DueDate | Date | |
| Status | Choice | New, Scoping, In progress, Delivered, Closed |
| AssignedTo | Person | |
| SubmittedOn | Date and time | Default = Created |
| DeliveredOn | Date and time | Set when Status = Delivered |
| DeliverableLink | Hyperlink | Link to the chart, table or memo |

## Screens and key Power Fx

**BrowseScreen** - gallery of open requests, newest first, colour by priority.

```powerfx
// Gallery Items
SortByColumns(
    Filter(AnalyticsRequests, Status.Value <> "Closed"),
    "DueDate", SortOrder.Ascending
)

// Priority colour on the gallery template's left bar
Switch(ThisItem.Priority.Value,
    "Quick-turn (48h)", RGBA(176, 58, 46, 1),
    "Standard (1 week)", RGBA(201, 162, 39, 1),
    RGBA(59, 139, 90, 1))
```

**SubmitScreen** - edit form with validation before saving.

```powerfx
// Submit button OnSelect
If(
    IsBlank(txtQuestion.Text) || IsBlank(txtDecision.Text),
    Notify("Please describe the question and the decision it supports.", NotificationType.Error),
    SubmitForm(frmRequest)
);

// Form OnSuccess
Notify("Request received. Quick-turn requests are answered within 48 hours.",
       NotificationType.Success);
Navigate(BrowseScreen, ScreenTransition.Fade)

// DueDate DefaultDate: two working days for quick-turn
If(ddPriority.Selected.Value = "Quick-turn (48h)",
   DateAdd(Today(), If(Weekday(Today()) >= 5, 4, 2), TimeUnit.Days),
   DateAdd(Today(), 7, TimeUnit.Days))
```

**DetailScreen** - analyst view that stamps delivery time.

```powerfx
// "Mark delivered" button OnSelect
Patch(AnalyticsRequests, galRequests.Selected,
    { Status: { Value: "Delivered" }, DeliveredOn: Now() })
```

## Power BI page: "Request Desk"

```dax
Turnaround Hours =
AVERAGEX (
    FILTER ( AnalyticsRequests, NOT ISBLANK ( AnalyticsRequests[DeliveredOn] ) ),
    DATEDIFF ( AnalyticsRequests[SubmittedOn], AnalyticsRequests[DeliveredOn], HOUR )
)

Quick-turn On Time % =
DIVIDE (
    CALCULATE ( COUNTROWS ( AnalyticsRequests ),
        AnalyticsRequests[Priority] = "Quick-turn (48h)",
        AnalyticsRequests[DeliveredOn] <= AnalyticsRequests[DueDate] ),
    CALCULATE ( COUNTROWS ( AnalyticsRequests ), AnalyticsRequests[Priority] = "Quick-turn (48h)" )
)
```

## Portfolio evidence to log

Answer 3 or 4 real 48-hour requests against your own datasets and record them in the app,
for example:

1. "Which 5 states had the most PA dollars obligated last fiscal year?" (P1)
2. "What is the forecast peak day for Thanksgiving week at ATL?" (P2)
3. "Is the current fiscal year behind on obligations compared with the last 3 years?" (P3)

Put a screenshot of the Request Desk page with real turnaround times in `docs/assets/`.
