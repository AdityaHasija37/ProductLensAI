import { useEffect } from "react";
import { BriefView } from "../components/BriefView";
import { ButtonLink, ErrorState, Skeleton, useToast } from "../components/ui";
import { api, ApiError, downloadBlob, fmtDate, useLoad } from "../lib";

/** Public, read-only view of a brief someone shared: /s/<token>. */
export function SharedPage({ token }: { token: string }) {
  // A 404 means the link is gone; anything else (offline, server error) can be retried.
  const [result, error, reload] = useLoad(
    () => api.shared(token).catch((e) => {
      if (e instanceof ApiError && e.status === 404) return "gone" as const;
      throw e;
    }),
    [token],
  );
  const data = result && result !== "gone" ? result : null;
  const toast = useToast();

  useEffect(() => {
    document.title = data ? `${data.brief.request.product} (shared) · ProductLens AI` : "Shared brief · ProductLens AI";
  }, [data]);

  if (error) return <div className="wrap page"><ErrorState message={error} retry={reload} /></div>;
  if (result === "gone")
    return (
      <div className="wrap page read stack">
        <h1 className="h1">This link isn't available</h1>
        <p className="muted">It may have been revoked by the person who shared it, or the address may be incomplete.</p>
        <div className="row">
          <ButtonLink to="/">ProductLens home</ButtonLink>
          <ButtonLink to="/examples/saved-cart-reminders" variant="secondary">See the example brief</ButtonLink>
        </div>
      </div>
    );
  if (!data) return <div className="wrap page read"><Skeleton lines={8} /></div>;

  const { brief } = data;
  async function download(name: "brief.md" | "brief.html") {
    try {
      downloadBlob(await api.render(brief, name), `productlens-${brief.meta.run_id}-shared.${name.split(".")[1]}`);
    } catch (e) {
      toast((e as Error).message);
    }
  }

  const notice = (
    <div className="callout callout-info" role="note">
      <strong>Shared read-only copy.</strong> Shared on {fmtDate(data.shared_at)}. The reviewer name and notes were
      written by the person who shared it. The owner can revoke this link at any time.
    </div>
  );
  const actions = (
    <div className="row no-print">
      <button className="btn btn-secondary" onClick={() => download("brief.md")}>Markdown</button>
      <button className="btn btn-secondary" onClick={() => download("brief.html")}>HTML</button>
      <button className="btn btn-secondary" onClick={() => window.print()}>Print or save as PDF</button>
      <ButtonLink to="/" variant="ghost">What is ProductLens?</ButtonLink>
    </div>
  );
  return (
    <div className="wrap page">
      <BriefView brief={brief} notice={notice} actions={actions} />
    </div>
  );
}
