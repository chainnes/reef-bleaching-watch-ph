# n8n webhook payloads

Reef Bleaching Watch PH can emit an n8n-compatible JSON body after each pipeline run.

## Preview the live payload

```bash
curl http://127.0.0.1:8000/api/webhooks/n8n/preview
```

## Dispatch

Set `N8N_WEBHOOK_URL` to an n8n Webhook node URL, then:

```bash
python3 scripts/run_pipeline.py --dispatch-webhook
```

or:

```bash
curl -X POST http://127.0.0.1:8000/api/webhooks/n8n/dispatch
```

The example file in this folder shows the field names an n8n workflow can map without extra reshaping. Live counts and site metrics come from the current digest.
