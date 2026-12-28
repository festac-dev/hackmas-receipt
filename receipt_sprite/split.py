"""Exact split-bill allocation and ledger summaries.

Splitting money with floats loses pennies; this allocates integer minor
units with the largest-remainder method so shares always sum exactly."""
def split_bill(total_minor, weights):
    """weights: {name: positive weight} -> {name: minor units}, exact sum."""
    if not isinstance(total_minor,int) or isinstance(total_minor,bool) or total_minor<0:
        raise ValueError("total_minor must be a non-negative integer (minor units)")
    if not isinstance(weights,dict) or not weights:
        raise ValueError("weights must be a non-empty dict")
    for k,v in weights.items():
        if not str(k).strip() or not isinstance(v,(int,float)) or isinstance(v,bool) or v<=0:
            raise ValueError("each share needs a name and a positive weight")
    total_w=sum(weights.values())
    raw={k:total_minor*v/total_w for k,v in weights.items()}
    shares={k:int(raw[k]) for k in weights}
    leftover=total_minor-sum(shares.values())
    for k in sorted(weights,key=lambda k:(-(raw[k]-shares[k]),str(k)))[:leftover]:
        shares[k]+=1
    assert sum(shares.values())==total_minor
    return shares
def summarise_history(entries):
    """entries: history summaries [{merchant,currency,total_minor,verdict,month?}]
    -> per-currency totals (never mixing currencies), verdict counts,
    top merchants. Currencies are kept separate on purpose."""
    if not isinstance(entries,(list,tuple)): raise ValueError("entries must be a list")
    by_cur={}; verdicts={}; merchants={}
    for e in entries:
        if not isinstance(e,dict): raise ValueError("each entry must be an object")
        cur=str(e.get("currency","")).upper() or "UNKNOWN"
        amt=e.get("total_minor")
        if not isinstance(amt,int) or isinstance(amt,bool):
            raise ValueError("total_minor must be integer minor units")
        d=by_cur.setdefault(cur,{"count":0,"total_minor":0})
        d["count"]+=1; d["total_minor"]+=amt
        verdicts[e.get("verdict","unknown")]=verdicts.get(e.get("verdict","unknown"),0)+1
        m=str(e.get("merchant","unknown"))[:60]
        merchants[m]=merchants.get(m,0)+1
    return {"receipts":len(entries),"by_currency":by_cur,"verdicts":verdicts,
            "top_merchants":sorted(merchants.items(),key=lambda kv:(-kv[1],kv[0]))[:5],
            "note":"Totals are per currency; no FX conversion is implied."}
def near_duplicates(entries):
    """Same currency+amount+date but different merchant/fingerprint:
    the classic double-claim shape exact fingerprinting misses."""
    groups={}
    for e in entries:
        key=(str(e.get("currency","")).upper(),e.get("total_minor"),str(e.get("date","")))
        groups.setdefault(key,[]).append(e)
    out=[]
    for key,group in groups.items():
        fps={g.get("fingerprint") for g in group}
        if len(group)>1 and len(fps)>1:
            out.append({"currency":key[0],"total_minor":key[1],"date":key[2],
                        "merchants":[g.get("merchant") for g in group],"count":len(group)})
    return out
