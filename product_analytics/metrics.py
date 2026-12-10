"""Order-level reliability and repeat purchasing, using the original DataCo CSV."""
import pandas as pd

def prepare_orders(raw):
    names = {"Order Id":"order_id","Customer Id":"customer_id",
             "order date (DateOrders)":"order_date","shipping date (DateOrders)":"shipping_date",
             "Shipping Mode":"shipping_mode","Delivery Status":"delivery_status",
             "Order Status":"order_status","Late_delivery_risk":"late_delivery_risk",
             "Days for shipping (real)":"actual_days","Days for shipment (scheduled)":"scheduled_days"}
    data = raw.rename(columns=names).copy()
    cols = list(names.values())
    missing = set(cols)-set(data.columns)
    if missing: raise ValueError(f"Missing columns: {sorted(missing)}")
    data = data[cols].copy()
    for col in ["order_date","shipping_date"]:
        data[col] = pd.to_datetime(data[col], errors="coerce")
    for col in ["late_delivery_risk","actual_days","scheduled_days"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=["order_id","customer_id","order_date"])
    if data.empty: raise ValueError("No valid orders")
    # Reject ambiguous order metadata rather than arbitrarily selecting one line.
    conflicts = data.groupby("order_id")[cols[1:]].nunique(dropna=False).gt(1).any(axis=1)
    if conflicts.any(): raise ValueError(f"{conflicts.sum()} orders have conflicting metadata")
    orders = data.drop_duplicates("order_id").copy()
    orders["delay_days"] = orders.actual_days - orders.scheduled_days
    return orders

def reliability(orders):
    # Canceled orders are not eligible for shipping reliability.
    eligible = orders.loc[~orders.order_status.str.upper().isin(["CANCELED","CANCELLED"]) & orders.delivery_status.str.upper().isin(["LATE DELIVERY","ADVANCE SHIPPING","SHIPPING ON TIME"]) & orders.late_delivery_risk.isin([0,1])].copy()
    return eligible.groupby("shipping_mode").agg(orders=("order_id","size"),
        late_orders=("late_delivery_risk","sum"),late_rate=("late_delivery_risk","mean"),
        mean_delay_days=("delay_days","mean")).reset_index()

def retention(orders, windows=(30,60,90)):
    # First observed non-canceled purchase per customer; repeat measured after shipping date.
    # Shipping date is only a proxy for service experience timing, not actual delivery timestamp.
    end = orders.order_date.max()
    valid = orders.loc[~orders.order_status.str.upper().isin(["CANCELED","CANCELLED"])].sort_values(["order_date","order_id"])
    first = valid.drop_duplicates("customer_id").copy()
    first = first.loc[first.late_delivery_risk.isin([0,1]) & first.delivery_status.str.upper().isin(["LATE DELIVERY","ADVANCE SHIPPING","SHIPPING ON TIME"]) & first.shipping_date.notna() & (first.shipping_date>=first.order_date)]
    later = valid[["customer_id","order_id","order_date"]].merge(first[["customer_id","order_id","shipping_date"]],on="customer_id",suffixes=("_repeat","_first"))
    later = later.loc[(later.order_id_repeat!=later.order_id_first)&(later.order_date>later.shipping_date)]
    next_date = later.groupby("customer_id").order_date.min()
    first["next_date"] = first.customer_id.map(next_date)
    out=[]
    for days in windows:
        cutoff = first.shipping_date + pd.Timedelta(days=days)
        cohort = first.loc[cutoff<=end].copy()
        cohort["repeat"] = cohort.next_date.notna() & (cohort.next_date<=cutoff.loc[cohort.index])
        for flag, group in cohort.groupby("late_delivery_risk"):
            out.append({"days":days,"cohort":"Late" if flag==1 else "Not late","customers":len(group),"repeat_customers":int(group.repeat.sum()),"repeat_rate":group.repeat.mean()})
    return pd.DataFrame(out,columns=["days","cohort","customers","repeat_customers","repeat_rate"])

def rice(reach, impact, confidence, effort):
    if reach<0 or impact<0 or not 0<=confidence<=1 or effort<=0:
        raise ValueError("Invalid RICE inputs")
    return reach*impact*confidence/effort

def simulate(orders, baseline, relative_reduction, cost_per_delay):
    if orders<0 or cost_per_delay<0 or not 0<=baseline<=1 or not 0<=relative_reduction<=1:
        raise ValueError("Invalid scenario inputs")
    avoided=orders*baseline*relative_reduction
    return {"delays_avoided":avoided,"new_rate":baseline*(1-relative_reduction),"gross_savings":avoided*cost_per_delay}
