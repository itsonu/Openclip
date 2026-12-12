"use client";
import type { ReactNode } from "react";
import { BrandDot, PlatformIcon } from "@/components/ds/icons";
import { Drawer } from "@/components/ds/overlay";
import { StatusPill, type StatusKey } from "@/components/ds/primitives";
import { originalThumbUrl, originalVideoUrl, type OriginalPublication as Row } from "@/lib/originals";
import { accountOf, platformOf, type Post } from "@/lib/posts";
import { fmtSlot } from "./parts";

const mins = (s: number) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
const Field = ({ label, children }: { label: string; children: ReactNode }) => (
  <div><p className="text-meta text-muted">{label}</p><div className="whitespace-pre-wrap break-words text-body">{children}</div></div>
);

/** Everything a delivery carries, read-only: the media itself, the copy per account, when and where it goes, and why it may not. */
export function PostPreview({ post, onClose }: { post: Post | null; onClose: () => void }) {
  const hero = post?.rows[0];
  const pieces = hero ? (hero.format === "carousel" ? hero.pieces.map((_, i) => i) : [0]) : [];
  const still = hero ? hero.format === "carousel" || hero.pieces[0] === "jpg" || hero.pieces[0] === "png" : false;
  return (
    <Drawer open={!!post} onClose={onClose} title={post?.title ?? "Preview"} wide>
      {post && hero && (
        <div className="flex flex-col gap-5">
          <div className="flex items-center gap-2 text-meta text-muted">
            {post.brand && <BrandDot brand={post.brand} />}
            <StatusPill status={post.stage as StatusKey} />
            <span className="capitalize">{hero.format}</span>
            {hero.file?.durationS ? <span>· {mins(hero.file.durationS)}</span> : null}
          </div>
          <div className="flex flex-col gap-3">
            {pieces.map((i) => (
              <div key={i} className="mx-auto w-full max-w-[300px] overflow-hidden rounded-card bg-thumb">
                {still
                  // eslint-disable-next-line @next/next/no-img-element
                  ? <img src={originalVideoUrl(hero.id, i)} alt={`${post.title}${pieces.length > 1 ? `, slide ${i + 1} of ${pieces.length}` : ""}`} className="w-full object-contain" />
                  : <video controls preload="metadata" playsInline aria-label={`Preview of ${post.title}`} poster={hero.has_thumbnail ? originalThumbUrl(hero.id) : undefined} src={originalVideoUrl(hero.id)} className="aspect-[9/16] w-full object-contain" />}
              </div>
            ))}
          </div>
          {post.hook && <Field label="Hook">{post.hook}</Field>}
          {post.rows.map((r: Row) => (
            <section key={r.id} className="flex flex-col gap-2.5 rounded-card border border-line bg-card p-3.5">
              <h3 className="flex flex-wrap items-center gap-2 text-body font-semibold">
                <PlatformIcon platform={platformOf(r)} size={16} />{accountOf(r)}
                <span className="font-normal text-muted">· {r.status.replace(/_/g, " ")}{r.publish_at ? ` · ${fmtSlot(r.publish_at)}` : ""}</span>
              </h3>
              {r.title && <Field label="Title">{r.title}</Field>}
              {(r.platform === "instagram" ? r.caption || r.instagram_caption : r.youtube_description || r.description) ? <Field label={r.platform === "instagram" ? "Caption" : "Description"}>{r.platform === "instagram" ? r.caption || r.instagram_caption : r.youtube_description || r.description}</Field> : null}
              {r.hashtags.length > 0 && <Field label="Hashtags">{r.hashtags.map((h) => `#${h.replace(/^#/, "")}`).join(" ")}</Field>}
              {r.audio && <Field label="Music">{r.audio.title} · {r.audio.artist}</Field>}
              {r.error && <p role="alert" className="text-body text-crit">{r.error}</p>}
              {r.problems.length > 0 && <Field label="Before it can be approved">{r.problems.join("\n")}</Field>}
              {r.url && <a href={r.url} target="_blank" rel="noreferrer" className="text-body font-medium text-accent-text underline-offset-[3px] hover:underline">Open the live post<span className="sr-only"> (new tab)</span></a>}
            </section>
          ))}
          <Field label="Rights">
            {hero.rights.publishable ? "Cleared to publish" : "Not cleared to publish"}{hero.rights.commercial ? "" : " · not for commercial use"}
            {hero.rights.reasons.length ? `\n${hero.rights.reasons.join("\n")}` : ""}
            {hero.rights.syntheticMedia ? "\nContains AI-generated media." : ""}
          </Field>
        </div>
      )}
    </Drawer>
  );
}
