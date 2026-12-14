# Star Schema & Database Architecture (`docs/star_schema.md`)

## 1. Schema Overview & Fact Grain
The database follows a **Star Schema** centered on `FACT_TRANSACTIONS` (grain: one unique credit card authorization event `txn_id`), surrounded by four normalized dimension tables (`DIM_CARDHOLDERS`, `DIM_CARDS`, `DIM_MERCHANTS`, `DIM_DATE`) plus a decoupled data-quality audit table (`QUARANTINE_TRANSACTIONS`).

## 2. Table Roles & Relationships
| Table Name | Role | Primary Key | Foreign Keys | Row Count |
|---|---|---|---|---|
| `FACT_TRANSACTIONS` | Central Fact Table | `txn_id` | `date_key`, `card_id`, `cardholder_id`, `merchant_id` | 25,080 |
| `DIM_CARDHOLDERS` | Customer Dimension | `cardholder_id` | — | 600 |
| `DIM_CARDS` | Payment Instrument Dimension | `card_id` | `cardholder_id` -> `DIM_CARDHOLDERS` | 750 |
| `DIM_MERCHANTS` | Merchant & MCC Dimension | `merchant_id` | — | 120 |
| `DIM_DATE` | Calendar Dimension | `date_key` | — | 731 |
| `QUARANTINE_TRANSACTIONS` | Standalone Audit / Rejection Table | `quarantine_id` | *Intentionally decoupled (no FK)* | 140 |

## 3. Why `QUARANTINE_TRANSACTIONS` Is Decoupled
`QUARANTINE_TRANSACTIONS` holds records that failed referential integrity (`orphan_card_id`, `orphan_merchant_id`), timestamp parsing, or numeric range checks (`amount <= 0` or corrupted outlier). Keeping it disconnected from the star schema prevents broken relationships in Oracle SQL and Power BI while preserving 100% auditability.

## 4. Draw.io Diagram Instructions
1. Open [app.diagrams.net](https://app.diagrams.net) and create a blank diagram.
2. Place `FACT_TRANSACTIONS` in the center using an **Entity Relation -> Table** shape.
3. Arrange `DIM_DATE` (top), `DIM_CARDHOLDERS` (left), `DIM_CARDS` (bottom-left), `DIM_MERCHANTS` (right), and `QUARANTINE_TRANSACTIONS` (standalone box at bottom-right).
4. Draw `1 -> N` crow's-foot connectors from each dimension's PK to the matching FK in `FACT_TRANSACTIONS` (plus `DIM_CARDHOLDERS` -> `DIM_CARDS`).
5. Export as `docs/star_schema_diagram.png` or import `docs/er_diagram.mmd` directly via **Arrange -> Insert -> Advanced -> Mermaid**.
