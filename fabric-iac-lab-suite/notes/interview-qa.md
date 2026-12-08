# Interview Q&A — write answers out loud, then check against docs

Format per question:
- **Q:** the question as an interviewer would ask it
- **A:** my answer (30–60 seconds spoken)
- **Evidence:** which lab/deliverable proves I actually did this

## Control plane & identity (Lab 0–1)

- Q: What is the difference between an Entra tenant, an Azure subscription, and a Fabric workspace? Where does identity, billing, capacity, membership, and data access each live?
- Q: Why doesn't an Azure role assignment give a user Fabric workspace access?
- Q: A user can sign in to Fabric but can't create a Lakehouse — how do you triage?
- Q: A pipeline gets 403 from the Fabric REST API — what's your check order?
- Q: Service principal vs workload identity federation (OIDC) for CI — why is OIDC preferred?

## Cost & capacity (Lab 2–3, 8)

- Q: Do Azure budget alerts stop spending? What are the real hard-stop options?
- Q: What is a Fabric Capacity Unit (CU)? What causes throttling and how do you diagnose it?
- Q: Pause vs resume vs delete vs stop for a paid capacity — what must happen to workspaces first?
- Q: How would you investigate a sudden cost spike?

## Data platform (Lab 4–5)

- Q: How does OneLake relate to ADLS Gen2? Why is there no "S3 bucket per project" model?
- Q: Lakehouse SQL analytics endpoint vs Fabric Warehouse — what's the difference?
- Q: Which workload for Bronze/Silver/Gold — notebook, Dataflow Gen2, or pipeline copy? Trade-offs?
- Q: How do you make an ingestion pipeline idempotent? What about late-arriving data?
- Q: Incremental vs full refresh for semantic models — when and why?

## Security & governance (Lab 6)

- Q: How do Fabric permission layers compose? Which one wins at the data layer?
- Q: RLS vs OLS in semantic models?
- Q: Where does Purview fit vs runtime authorization?
- Q: A user sees data they shouldn't — how do you find and fix the broadest grant?

## DevOps (Lab 7)

- Q: What belongs in Terraform vs Fabric Git integration vs portal clicks? Why can't trial capacity be Terraform-managed?
- Q: How do you keep DEV/Test/Prod bindings parameterized?
- Q: What must you catch in a Terraform plan before applying?
- Q: Deployment pipelines (Fabric-native) vs fabric-cicd in GitHub Actions — trade-offs?

## Migration stories (from AWS background)

- Q: How would you migrate a Glue ETL job + Athena query pattern to Fabric?
- Q: What would you do differently on Fabric than you did on AWS?

## Incident stories (Lab 9 / capstone)

- Q: Tell me about a data pipeline failure you diagnosed. (Use a break/fix drill as the story: symptom → evidence → root cause → fix → prevention.)