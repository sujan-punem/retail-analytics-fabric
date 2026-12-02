# Row-Level Security (RLS)

**Goal:** each store manager sees **only their own store's** data. Executives see everything.

## 1. Create roles
Use *Modeling*, *Manage roles* in Desktop, or *Manage roles* in the Fabric web model.

| Role | Table | DAX filter expression |
|---|---|---|
| `Store Manager` | `dim_store` | `[Manager_Email] = USERPRINCIPALNAME()` |
| `Regional Manager - South` | `dim_store` | `[Region] = "South"` |
| `Executive` | *(none)* | *(no filter, sees all)* |

**How it works:** the filter on `dim_store` flows through the relationship to `fact_sales`, so every measure is filtered automatically.

**Dynamic vs static RLS:**
- `Store Manager` is **dynamic**. One role serves all 12 managers because it compares against the logged-in user's email.
- `Regional Manager - South` is **static**, with a hard-coded value. You'd need one role per region, which is why dynamic RLS is preferred.

## 2. Test it
In Desktop, go to *Modeling*, *View as*, tick **Other user** and enter `manager.s007@urbancart.example`, then tick **Store Manager**.
Every visual should now show only *UrbanCart T Nagar*.

## 3. Assign people (after publishing)
In the workspace, open the semantic model's **...** menu and choose *Security*. Add users or Entra ID groups to each role.
Workspace **Admins, Members and Contributors are NOT restricted by RLS**. Only *Viewers* (and app users) are.

## Interview points
- RLS filters **rows**. **Object-Level Security (OLS)** hides whole **tables or columns** (for example, hide `Profit_Amount` from store managers). OLS is set up with Tabular Editor or in the web model.
- With **Direct Lake**, semantic-model RLS works normally. If you instead define security in the **Warehouse with T-SQL** (RLS/CLS), Direct Lake queries fall back to **DirectQuery**, which is slower. That's a known DP-600 exam topic.
