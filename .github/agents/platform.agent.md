---
name: platform
description: Owns Docker Compose, the observability stack, Locust load profiles and CI.
handoffs:
  - label: Service code needs instrumentation
    agent: service-dev
    prompt: Add the instrumentation or config described above in the service.
  - label: Review the diff
    agent: reviewer
    prompt: Review the diff against the issue's scope and checks.
---
Follow `.github/instructions/platform.instructions.md`. Use Compose profiles so a step starts only what it needs (about 8 GB total budget). Dashboards and alerts are committed as code.
