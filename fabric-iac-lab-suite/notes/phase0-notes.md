# Phase 0 notes — setup and the identity lesson (2026-12-06)

## What was set up

- Azure CLI 2.94.0 (user-local venv at `~/.local/azure-cli`, `az` symlinked into `~/.local/bin`)
- Terraform v1.17.3 (official binary, SHA256-verified against HashiCorp sums, installed to `~/.local/bin`)
- `terraform/terraform.tfvars` created from the example; provider `microsoft/fabric ~> 1.15` initialized
- Note: Terraform provider plugins fail to start inside the Zed agent sandbox (go-plugin
  handshake blocked); `init`/`plan`/`import` must run unsandboxed or in a normal terminal.

## The identity incident (Lab 1 lesson, arriving early)

`terraform import` failed with `Unauthorized` / `InsufficientPrivileges` even though
`az login` had succeeded. Root cause chain:

1. The machine had two Microsoft identities in play:
   - `<personal-msa>` (personal MSA account) — owns a *different* personal workspace
     (Pro licensing, empty)
   - `<lab-account>` (lab UPN) — owns the lab workspace
     (Trial licensing, contains `FabricHandsOnLakehouse`)
2. Both identities live in the **same tenant** (`<tenant-id>`,
   "Default Directory"), so a valid token for one is *not* automatically valid for the
   other's resources. Token audience was correct (`api.fabric.microsoft.com`); the
   *subject* was wrong.
3. Diagnostic that found it: `notes/diag-items.sh` — decodes the access token
   (who am I), lists workspaces + items per workspace, lists capacities. Re-run it
   after any `az login` to confirm which identity Terraform will use.

## Verified environment facts (as the lab account)

- Workspace: `<workspace-id>` "My workspace" (Personal, Trial)
- Trial capacity: `<trial-capacity-id>` FTL4, Australia East, Active
  (created 2026-12-06 — the 60-day clock started then; note the expiry date)
- Also present: `<ppu-capacity-id>` "Premium Per User - Reserved" PP3, Australia East
- Items in lab workspace:
  - Lakehouse `FabricHandsOnLakehouse` = `<lakehouse-id>`
  - its SQLEndpoint = `<sql-endpoint-id>` (already provisioned — Lab 4 ready)

> IDs redacted before commit. Real values live only in local-only `terraform/terraform.tfvars`
> (gitignored) and the Fabric portal.

## Phase 0 result (checkpoint reached)

- `terraform import fabric_lakehouse.hands_on '<workspace-id>/<lakehouse-id>'` succeeded as the lab account.
- First post-import plan showed benign drift (`~ update in-place`): computed attributes
  (`default_schema`, OneLake paths, SQL endpoint properties) refreshing into state plus the
  `definition_update_enabled` default. Read it as state-refresh noise, not a real mutation.
- `terraform apply` (0 added, 1 changed, 0 destroyed) → next plan: **"No changes"**. Checkpoint passed.
- Lesson: a `-> (known after apply)` on computed/read-only attributes is not a real change;
  real mutations show concrete old → new values. Distinguishing these is the core plan-reading skill.
- Housekeeping for later: if this folder becomes a git repo, ignore `terraform.tfstate*`,
  `.terraform/`, and `.terraform.lock.hcl` stays committed; never commit secrets.

## Operational lesson

Fabric "Unauthorized" is usually an *identity/tenant* problem, not a permissions-tuning
problem. Check the token subject first (`notes/diag-whoami.sh`), then workspace ownership,
before touching role assignments. Never assume "I can log in" = "I can see the resource".