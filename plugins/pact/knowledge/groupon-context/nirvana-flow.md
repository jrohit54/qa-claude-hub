# Pact Nirvana — Full Flow at your company

> ASCII version for terminal and Claude output.
> Source of truth: `assets/nirvana-flow.mmd` (Mermaid).
> To update: edit the .mmd first, then update this file to match. One PR, both files.

---

## Consumer Journey  (GAPI, BRS)

```
PR opened
  │
  ├─[1] Run consumer pact tests
  │      └─ generates pact JSON files
  │
  ├─[2] Publish pacts to broker
  │      --branch $(git branch --show-current)
  │      --consumer-app-version $(git rev-parse HEAD)
  │
  ├─[3] can-i-deploy --to-environment staging-us-central1
  │      ├─ ✅ verified  → proceed to merge
  │      └─ ⏳ pending   → retrying (--retry-while-unknown=30 --retry-interval=10)
  │              │
  │              └─ Pact Broker webhook fires automatically
  │                    → provider workflow_dispatch
  │                    → provider verifies PACT_URL
  │                    → result stored in broker
  │                    → retry resolves ✅
  │
  ├─[4] Merge PR → deploy to staging
  │
  └─[5] record-deployment --environment staging-us-central1
         └─ broker now tracks this SHA as deployed
            (enables deployedOrReleased selector on provider side)
```

---

## Provider Journey  (TPIS, VIS)

```
PR opened
  │
  ├─[1] Run provider verification
  │      consumerVersionSelectors:
  │        { mainBranch: true }           ← verifies consumer's default branch
  │        { deployedOrReleased: true }   ← verifies what is deployed in staging
  │        { matchingBranch: true }       ← verifies matching branch (coordinated dev)
  │      enablePending: true
  │      includeWipPactsSince: "<past date>"
  │
  ├─[2] Publish verification results
  │      ├─ soft gate (continue-on-error: true) during onboarding
  │      └─ hard gate after Nirvana step 5 is confirmed
  │
  ├─[3] Merge PR → deploy to staging
  │
  └─[4] record-deployment --environment staging-us-central1
         └─ { deployedOrReleased: true } selector now matches this version
            consumers running can-i-deploy will see this as a valid deployed version
```

---

## Webhook-Triggered Verification  (automatic, no developer action)

```
Consumer publishes pact (step 2 above)
  │
  └─ Pact Broker fires webhook
       POST https://github.yourcompany.com/api/v3/repos/{org}/{repo}
                /actions/workflows/contract_tests.yml/dispatches
       Body: { PACT_URL, PROVIDER_VERSION }
         │
         └─ Provider CI: workflow_dispatch
              │
              ├─[1] Fetch specific pact (PACT_URL — immutable, targeted)
              ├─[2] Run verification against that pact only
              └─[3] Publish result to broker
                     └─ consumer can-i-deploy retry resolves ✅
```

---

## Nirvana Step → Audit Dimension Mapping

Use this table when generating the Nirvana Progress section in `/pact:review`.

| Nirvana Step | Description | Source dimension(s) |
|:---:|---|---|
| 1 | Consumer tests exist | Dim 1 |
| 2 | Pacts published with branch + SHA | Dim 2 |
| 3 | Provider verifies in CI and publishes results | Dim 4 |
| 4 | Webhook triggers targeted verification | Dim 8 |
| 5 | can-i-deploy gate present in pipeline | Dim 7 (can-i-deploy step) |
| 6 | Deploy step present in pipeline | Dim 7 (deploy step) |
| 7 | record-deployment wired after deploy | Dim 7 (record-deployment step) |
| 8 | deployedOrReleased selector + pending/WIP pacts | Dim 5 + Dim 6 |

Steps 5–7 all derive from Dimension 7. Decompose by checking which specific
pipeline steps (can-i-deploy, deploy, record-deployment) were found or missing
in the Dim 7 audit notes.

---

## Role-Based Scope

| Role | Steps that apply | Steps that are N/A |
|---|---|---|
| Consumer-only | 1, 2, 4, 5, 6, 7 | 3, 8 (provider-side) |
| Provider-only | 3, 4, 5, 6, 7, 8 | 1, 2 (no consumer tests to write) |
| Bidirectional (consumer + provider) | All 8 | None |

---

## Reference

- Full visual: `assets/nirvana-flow.mmd` (Mermaid, renders on GitHub)
- Generate PNG: `bash scripts/generate-diagram.sh`
- Upstream guide: https://docs.pact.io/pact_nirvana
- YourCompany nirvana guide: https://github.com/PauloGoncalvesBH/contract-test-nirvana
