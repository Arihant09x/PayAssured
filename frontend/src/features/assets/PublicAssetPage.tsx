import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusBadge } from "@/components/common/StatusBadge";
import { assetService } from "@/services/asset.service";
import { formatDate, formatLabel } from "@/lib/formatters";

export function PublicAssetPage() {
  const { token = "" } = useParams();
  const query = useQuery({ queryKey: ["public-asset", token], queryFn: () => assetService.getPublicAsset(token), retry: false });
  return <main className="min-h-screen bg-background px-4 py-10 text-foreground"><div className="mx-auto max-w-xl">
    <header className="mb-6 flex items-center gap-3"><img src="/assets/payassured-mark.svg" className="h-10 w-10" alt="PayAssured"/><div><div className="font-semibold">PayAssured</div><div className="text-xs text-muted-foreground">Smart IT Asset & Subscription Management</div></div></header>
    {query.isLoading ? <Card><CardContent className="p-8 text-center">Loading asset information…</CardContent></Card> : query.isError || !query.data ? <Card><CardContent className="p-8 text-center"><h1 className="font-semibold">Asset information unavailable</h1><p className="mt-2 text-sm text-muted-foreground">This QR link may be invalid, revoked, or disabled.</p></CardContent></Card> : <Card><CardHeader><p className="text-xs font-medium uppercase tracking-wider text-primary">Public asset information</p><CardTitle>{query.data.asset_name}</CardTitle></CardHeader><CardContent className="space-y-4 text-sm"><div className="flex justify-between"><span className="text-muted-foreground">Category</span><span>{formatLabel(query.data.asset_category)}</span></div>{query.data.asset_code && <div className="flex justify-between"><span className="text-muted-foreground">Asset code</span><span>{query.data.asset_code}</span></div>}<div className="flex justify-between"><span className="text-muted-foreground">Brand / model</span><span>{query.data.brand} {query.data.model}</span></div><div className="flex justify-between"><span className="text-muted-foreground">Status</span><StatusBadge status={query.data.asset_status}/></div>{query.data.warranty_expiry_date && <div className="flex justify-between"><span className="text-muted-foreground">Warranty expiry</span><span>{formatDate(query.data.warranty_expiry_date)}</span></div>}<p className="border-t pt-3 text-xs text-muted-foreground">Updated {formatDate(query.data.updated_at)} · Public asset information</p></CardContent></Card>}
  </div></main>;
}
