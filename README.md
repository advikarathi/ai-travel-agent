# Lark

A budget-first trip planner built in Python and Streamlit. Tell Lark where you're going (or ask where you *can* go), when, who's coming and what the whole trip may cost. It picks a flight, a place to stay and what to do each day, keeps it all inside the budget, and links every item to the real booking page.

Everything it uses is free: an OpenAI-compatible LLM (the school's Claude server or Gemini's free tier), live fares from Google Flights through the open-source `fast-flights` library, weather from Open-Meteo, and photos and map points from Wikipedia. No paid APIs.

## What it does

- **Plans a trip from one sentence.** "Two of us, Boston to Lisbon, 5 nights in June, $3200."
- **Finds a destination.** "Where can we go from Boston for $2,500 in April?" Lark prices all 20 cities for your exact trip, and the LLM picks one and explains why, showing the others it compared.
- **Live flight fares.** Real round-trip prices from Google Flights for your dates. Hotel and activity prices are Lark's estimates, labelled as such, with links to the live rates.
- **Weather-aware days.** A real forecast for trips in the next 16 days, otherwise last year's weather on the same dates. The LLM puts indoor plans on the wet days.
- **Plans around you.** Pace, how much walking, and food needs (sidebar, under *About you*).
- **Answers questions about the trip.** "What should I pack?", "Is this too rushed?", "Why not the nonstop?" are answered from the plan, without replanning it.
- **Photos and maps.** Destination and landmark photos from Wikipedia, and a map of each day's stops.
- **Take it with you.** Download the plan as a PDF or add it to your calendar (.ics), and save trips to a CSV file.
- **Fare watch.** Under *Saved trips*, **Check fares** searches each saved trip's route and dates again and says whether the flight got cheaper since you saved it, so you know whether to book now or wait.

## Who it's for and how it would make money

**The problem.** Planning a trip on a budget takes many tabs, and you only learn the total at the end. Students start from a budget, not a place.

**The user.** College students and recent grads planning short trips with one or two friends. Our persona is Riya, a Boston college senior with $3,200 for five nights with her roommate.

**Revenue (proposed; the app earns nothing yet).**

1. **Affiliate commissions.** Booking.com pays affiliates a share of its commission (we assume 25–40%). Viator pays 8% on completed bookings and GetYourGuide up to 8%. The optional `LARK_BOOKING_AID` and `LARK_VIATOR_PID` settings are how this would be switched on: paid activities already link to Viator tours.
2. **Lark Plus** at $4.99 a month for automatic fare-watch alerts and group trips.

**Illustrative math (assumptions, not real terms).** On Riya's demo trip, a $640 stay at an assumed 15% commission is about $96; Lark's 25–40% share is $24–$38. One $84 tour at 8% adds about $7. That is roughly $30–$45 per booked trip.

## How it works

Each chat turn goes through `lark.agent.respond(message, state, current_plan)`:

1. **The LLM reads the request** and turns it into trip fields (origin, destination, dates, budget, travelers, vibe), or recognises a question about the plan on screen and answers it. A rule-based parser runs first and fills in what the model leaves out.
2. **Lark asks for whatever is missing**, one question at a time. It never plans without a budget.
3. **If no city was named, the LLM picks one** from all 20, each priced for this exact trip on estimates (no live lookups while comparing).
4. **Code gathers the options**: live Google Flights fares (or estimates), stays and activities from `lark/catalog.py`, and the weather for each day.
5. **The LLM chooses and writes**: one flight, one stay, the activities, a day-by-day plan matched to the weather and the traveler's profile, and the trade-offs it made.
6. **Code checks the choice.** Totals are recomputed from the options. Over budget: the priciest extras are trimmed. Anything invented: the rule-based plan is used instead, and the app says so.

## Design, as built

The storyboard and UML diagrams match the code in this repo.

**Storyboard.** A new traveler's path through the app, from one sentence to a saved trip.

![Six-panel storyboard of a traveler planning a Lisbon trip with Lark](docs/storyboard.png)

**Use case diagram.** What the traveler can do, and the outside services Lark relies on.

![Lark use case diagram](docs/use-case-diagram.png)

**Component diagram.** 12 components in four layers: interface, agent, planning and data.

![Lark component diagram](docs/component-diagram.png)

**Activity diagram.** The core use case, "Plan a trip", across the traveler, the agent, the LLM and the planner.

![Lark activity diagram for planning a trip](docs/activity-diagram.png)

### What changed since Milestones I and II

| | Then | Now, and why |
|---|---|---|
| Milestone I | Project Pulse, a group-project tracker on Google Docs | Pivoted to Lark after feedback that the app needed Python and real value from an LLM |
| Milestone II | Streamlit app, 29 tests, old FastAPI version kept for reference | 120 tests; the FastAPI files were removed so the repo matches the app |
| AI design | The LLM read the request and picked the trip; code audited the pick | The LLM also picks the city and answers questions; code also checks what it says about flights and other cities |
| Features | 10 cities; plan, change, save | 20 cities, plus the destination finder, weather, travel profile, PDF and calendar export, and fare watch |
| Diagrams | Drawn for Project Pulse | Redrawn for Lark as built |

## Run it

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env          # then set LARK_LLM_API_KEY, LARK_LLM_BASE_URL, LARK_LLM_MODEL
.\.venv\Scripts\python.exe -m streamlit run app.py
```

macOS or Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env            # then set LARK_LLM_API_KEY, LARK_LLM_BASE_URL, LARK_LLM_MODEL
.venv/bin/python -m streamlit run app.py
```

Then open http://localhost:8501.

### LLM settings

Read from `.streamlit/secrets.toml`, then environment variables, then `.env`:

| Setting | Meaning |
|---|---|
| `LARK_LLM_API_KEY` | API key (required) |
| `LARK_LLM_BASE_URL` | Any OpenAI-compatible endpoint, such as the school's Claude server or `https://generativelanguage.googleapis.com/v1beta/openai/` |
| `LARK_LLM_MODEL` | Model name at that endpoint |
| `LARK_LLM_FALLBACK_MODEL` | Optional backup model, used when the main one is busy, slow or unknown |
| `LARK_BOOKING_AID` | Optional Booking.com affiliate ID, added to every stay link |
| `LARK_VIATOR_PID` | Optional Viator partner ID, added to the tour links on paid activities |

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest            # 120 tests, fake model, no network, no cost
.\.venv\Scripts\python.exe evaluate.py           # the 10-request evaluation set against the real model
.\.venv\Scripts\python.exe evaluate.py --estimates   # same, without live fares (faster)
```

On macOS or Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`.

`evaluate.py` runs 10 realistic requests (from a solo weekend to a family week, plus a destination search) and reports how many plans came back, stayed under budget, added up, used the LLM's own pick and got live fares, plus the time per plan. Results are saved to `data/eval_results.csv`.

## Deploy (Streamlit Community Cloud, free)

1. Push this repo to GitHub (`.env` and `.streamlit/secrets.toml` are ignored, so keys stay off GitHub).
2. At [share.streamlit.io](https://share.streamlit.io), sign in with GitHub, choose **Create app**, pick `advikarathi/ai-travel-agent`, branch `main`, main file `app.py`, and Python 3.12 under **Advanced settings**.
3. In **Advanced settings → Secrets**, paste the LLM settings in TOML form:
   ```toml
   LARK_LLM_API_KEY = "..."
   LARK_LLM_BASE_URL = "..."
   LARK_LLM_MODEL = "..."
   LARK_LLM_FALLBACK_MODEL = "..."
   ```
4. Deploy, and share the link.

On a hosted server, Google Flights may not answer requests from a data centre; Lark then uses estimated fares and says so. The school's Claude server may also only accept requests from campus or VPN; if so, use Gemini's free tier for the hosted version. Saved trips on the hosted app reset when it restarts.

## Layout

```
app.py              Streamlit app
evaluate.py         10-request evaluation set
lark/agent.py       respond(): LLM reading, destination pick, planning, questions, budget checks
lark/llm.py         OpenAI-compatible client, retries, backup model
lark/parse.py       rule-based parser and follow-up questions
lark/plan.py        priced options, city comparison, rule-based planner
lark/catalog.py     built-in inventory (20 destinations, 30 departure cities)
lark/live.py        live Google Flights fares (fast-flights), cached
lark/extras.py      weather (Open-Meteo), photos and map points (Wikipedia), cached
lark/look.py        the travel-style layout
lark/links.py       booking and map links
lark/export.py      PDF and calendar export
lark/storage.py     saved trips CSV
lark/fares.py       fare watch: re-price a saved trip's flight
tests/              pytest suite (fake model, no network)
docs/               storyboard and UML diagrams
```

## Progress since Milestone II

The remaining tasks from our Milestone II check-in, and what happened to each:

| Remaining task at Milestone II | Status | What happened |
|---|---|---|
| Test live fares across routes and dates | Done | Live Google fares answered on 8 of 10 evaluation trips |
| Find a free source for hotel prices | Dropped | None is free and allowed; we kept labeled estimates with links to live rates |
| Add more destinations | Done | Doubled from 10 to 20, each with stays, activities and a night out |
| Speed up a plan for the live demo | Measured | Median 16 s per plan with live fares; slowest 18 s |
| Test the chat changes | Done | Cheaper, nicer room, more food and shorter all have tests; checked live with the real model |
| Update the storyboard and UML diagrams | Done | Redrawn for Lark, including fare watch (see above) |
| Write the final README | Done | This file |

Latest evaluation (Dec 1, real model, live fares): 10/10 plans came back, 10/10 stayed under budget, 10/10 totals added up and 10/10 used the model's own pick. An earlier run found one destination search going $172 over once live fares arrived; Lark now switches to the next city that fits.

## Limits

- Hotel and activity prices are estimates; there's no free, allowed source for live hotel rates.
- 20 destinations (Amsterdam, Athens, Barcelona, Berlin, Cancún, Dublin, Lisbon, London, Madrid, Marrakech, Mexico City, Montreal, New Orleans, Paris, Prague, Reykjavik, Rome, San Juan, Seoul, Tokyo), each with a hand-picked inventory of stays and activities.
- Fare watch checks when you press the button; it doesn't send alerts on its own yet.
- A plan takes about 16 seconds, mostly waiting on live fares and the model.
- Saved trips live in a CSV file on one computer; there are no accounts yet.
- Google Flights can change its page, which would stop live fares until `fast-flights` is updated; estimates take over meanwhile.
