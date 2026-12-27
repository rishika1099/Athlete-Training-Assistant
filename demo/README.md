# Demo

**[Try the live app](https://athlete-training-assistant-351650350866.us-central1.run.app)**

It runs on Google Cloud, on a credit that ends in February 2027. The first visit may be slow while the server starts, and there is a limit on requests.

If it is offline, these 29 screenshots walk through the app.

Taken on 26 December 2026 from the app running locally, with real Claude responses and the sample data in `backend/data`. The three "unavailable" cases were created on purpose with an invalid API key or a blocked connection.

- [Asking a question](#asking-a-question)
- [Unusual questions](#unusual-questions)
- [Exercise recommendations](#exercise-recommendations)
- [On a phone](#on-a-phone)
- [When something is unavailable](#when-something-is-unavailable)

## Asking a question

### Start screen

Type a question, use the microphone, or pick a suggestion.

![Start screen](screenshots/01-home.png)

### Question typed in

Plain English, no SQL needed.

![Question typed in](screenshots/02-question-typed.png)

### Working

Each step is shown while the answer is prepared.

![Working](screenshots/03-loading.png)

### Answer with a bar chart

The question, matched metrics, generated SQL, chart, table and follow-up questions.

![Answer with a bar chart](screenshots/04-bar-chart.png)

### Trend over time

Average fatigue by date, as a line chart.

![Trend over time](screenshots/05-line-chart.png)

### Two measures compared

Sleep against fatigue. Lower sleep goes with higher fatigue in this small sample.

![Two measures compared](screenshots/06-scatter-chart.png)

### Longer ranking

More than six rows switches to horizontal bars.

![Longer ranking](screenshots/07-long-ranking.png)

### Match against training

Average distance for each session type.

![Match against training](screenshots/08-comparison.png)

### Single number

No chart is drawn when one number is the whole answer.

![Single number](screenshots/09-single-number.png)

### Multi-step question

The top athlete in each position.

![Multi-step question](screenshots/10-multi-step-question.png)

### Follow-up questions

Suggested next questions appear under the table.

![Follow-up questions](screenshots/11-follow-up-questions.png)

### Feedback and history

Thumbs up given, with earlier questions listed on the left.

![Feedback and history](screenshots/12-feedback-and-history.png)

## Unusual questions

### Vague question

The app asks what was meant and offers questions it can answer.

![Vague question](screenshots/13-vague-question.png)

### No matching data

It says no rows matched instead of making up an answer.

![No matching data](screenshots/14-no-matching-data.png)

### Request to delete data

Refused. The database connection is also read-only.

![Request to delete data](screenshots/15-delete-request.png)

## Exercise recommendations

### Athlete panel

Opens when an athlete's name is clicked in a result.

![Athlete panel](screenshots/16-athlete-panel.png)

### Tired athlete

Fatigue is 50, so only low-intensity exercises are allowed.

![Tired athlete](screenshots/17-tired-athlete.png)

### Moderate fatigue

Fatigue is 40, so high intensity is left out.

![Moderate fatigue](screenshots/18-moderate-fatigue.png)

### No wellness data

The panel says that no limit was applied.

![No wellness data](screenshots/19-no-wellness-data.png)

### Injury entered

A sore knee removes high-intensity exercises and changes the picks.

![Injury entered](screenshots/20-athlete-with-injury.png)

### Tired athlete, sprint request

The low-intensity limit still holds when explosive work is requested.

![Tired athlete, sprint request](screenshots/21-tired-but-asks-for-sprints.png)

### Search without an athlete

Exercises for a described need.

![Search without an athlete](screenshots/22-general-search.png)

### Limited equipment

Only exercises that use a band, dumbbells or no equipment.

![Limited equipment](screenshots/23-limited-equipment.png)

## On a phone

### Start screen on a phone

The question box comes first.

<img src="screenshots/28-phone-home.png" alt="Start screen on a phone" width="390">

### Answer on a phone

The page moves to the answer when a question is sent.

<img src="screenshots/29-phone-answer.png" alt="Answer on a phone" width="390">

### Exercises on a phone

The exercise panel at 390 pixels wide.

<img src="screenshots/27-phone-exercise-panel.png" alt="Phone size" width="390">

## When something is unavailable

### AI down, exercises still work

The closest search matches are shown, with a note.

![AI down, exercises still work](screenshots/24-ai-unavailable-exercises.png)

### AI down, question asked

A plain error message. The server is still connected.

![AI down, question asked](screenshots/25-ai-unavailable-question.png)

### Server offline

The status in the top bar changes to Offline.

![Server offline](screenshots/26-server-offline.png)
