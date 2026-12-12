# Tabiyat core — stub

Contract-shaped fake API for the three client lanes. No database and no model
calls. It is safe to run while the real core is under construction.

```bash
pip install fastapi uvicorn
INTERNAL_API_KEY=dev-internal-key uvicorn stub.app:app --port 8080
```

Pick a scenario with the `X-Demo-Scenario` header (`normal`, `only_2_reviews`,
`no_clinics`, `emergency`) or let the request text choose one.
