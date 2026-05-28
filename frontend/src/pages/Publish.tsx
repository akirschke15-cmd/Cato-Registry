import { useState } from "react";
import { useForm, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { TYPES, CATEGORIES } from "../data/lookups";
import type { AssetType, Category } from "../data/types";

// ---------------------------------------------------------------------------
// Zod schema — mirrors backend AssetCreate
// ---------------------------------------------------------------------------

const ALL_TYPES = Object.keys(TYPES) as AssetType[];
const ALL_CATEGORIES = Object.keys(CATEGORIES) as Category[];

const publishSchema = z.object({
  name: z
    .string()
    .min(1, "Name is required")
    .max(128, "Name must be 128 characters or fewer"),
  title: z
    .string()
    .min(1, "Title is required")
    .max(160, "Title must be 160 characters or fewer"),
  summary: z
    .string()
    .min(1, "Summary is required")
    .max(320, "Summary must be 320 characters or fewer"),
  description_markdown: z.string().optional(),
  category: z.enum(ALL_CATEGORIES as [Category, ...Category[]]),
  type: z.enum(ALL_TYPES as [AssetType, ...AssetType[]]),
  tags_raw: z.string().optional(),
  version: z.string().min(1, "Version is required"),
  license: z.string().min(1, "License is required"),
  language_raw: z.string().optional(),
  github: z.string().optional(),
  source: z.enum(["github", "manual"]),
  install_json: z.string().optional(),
});

type PublishFormValues = z.infer<typeof publishSchema>;

// ---------------------------------------------------------------------------
// Server-side error shape (FastAPI 422 detail)
// ---------------------------------------------------------------------------

interface ValidationError {
  loc: (string | number)[];
  msg: string;
  type: string;
}

interface UnprocessableEntityError {
  detail: ValidationError[] | string;
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function splitComma(raw: string | undefined): string[] {
  if (!raw) return [];
  return raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function typesForCategory(cat: Category): AssetType[] {
  return ALL_TYPES.filter((t) => TYPES[t].cat === cat);
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function Publish() {
  const navigate = useNavigate();
  const [showInstall, setShowInstall] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    control,
    watch,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<PublishFormValues>({
    resolver: zodResolver(publishSchema),
    defaultValues: {
      version: "0.0.1",
      license: "MIT",
      source: "manual",
      category: "claude_code",
      type: "skill",
    },
  });

  const selectedCategory = watch("category");
  const availableTypes = typesForCategory(selectedCategory);

  const onSubmit = async (values: PublishFormValues) => {
    setServerError(null);

    // Validate type is valid for the selected category (belt-and-suspenders)
    if (TYPES[values.type].cat !== values.category) {
      setError("type", {
        message: "Selected type is not valid for the chosen category",
      });
      return;
    }

    // Parse optional JSON install spec
    let install: Record<string, unknown> | undefined;
    if (values.install_json && values.install_json.trim()) {
      try {
        install = JSON.parse(values.install_json) as Record<string, unknown>;
      } catch {
        setError("install_json", { message: "Invalid JSON" });
        return;
      }
    }

    const payload = {
      name: values.name,
      title: values.title,
      summary: values.summary,
      description_markdown: values.description_markdown || "",
      category: values.category,
      type: values.type,
      tags: splitComma(values.tags_raw),
      version: values.version,
      license: values.license,
      language: splitComma(values.language_raw),
      github: values.github || null,
      source: values.source,
      install: install ?? {},
    };

    try {
      const res = await api.post<{ slug: string }>("/assets", payload);
      navigate(`/asset/${res.data.slug}`);
    } catch (err: unknown) {
      if (!err || typeof err !== "object") {
        setServerError("An unexpected error occurred.");
        return;
      }

      const axiosErr = err as {
        response?: { status: number; data: unknown };
      };

      if (!axiosErr.response) {
        setServerError("Network error — could not reach the server.");
        return;
      }

      const { status, data } = axiosErr.response;

      if (status === 401) {
        navigate("/login");
        return;
      }

      if (status === 409) {
        setError("name", {
          message: "A slug derived from this name already exists. Choose a different name.",
        });
        return;
      }

      if (status === 422) {
        const body = data as UnprocessableEntityError;
        if (typeof body.detail === "string") {
          setServerError(body.detail);
        } else if (Array.isArray(body.detail)) {
          // Surface each field error inline where possible
          for (const ve of body.detail) {
            const field = ve.loc[ve.loc.length - 1];
            if (typeof field === "string" && field in publishSchema.shape) {
              setError(field as keyof PublishFormValues, { message: ve.msg });
            } else {
              setServerError(ve.msg);
            }
          }
        }
        return;
      }

      setServerError(`Server error (${status}). Please try again.`);
    }
  };

  return (
    <div className="container" style={{ padding: "64px 0", maxWidth: 680 }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>
        Publish
      </div>
      <h1 style={{ fontSize: 40, marginBottom: 4 }}>Add an asset</h1>
      <p className="muted" style={{ marginBottom: 32 }}>
        Share a Claude Code extension or internal tool with the CATO team.
      </p>

      {serverError && (
        <div
          role="alert"
          style={{
            background: "var(--red-muted, #fee)",
            border: "1px solid var(--red, #c00)",
            borderRadius: 6,
            padding: "12px 16px",
            marginBottom: 24,
            color: "var(--red, #c00)",
          }}
        >
          {serverError}
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} noValidate>
        {/* ------------------------------------------------------------------ */}
        {/* Identity */}
        {/* ------------------------------------------------------------------ */}
        <fieldset style={{ border: "none", padding: 0, marginBottom: 32 }}>
          <legend
            style={{
              fontWeight: 600,
              fontSize: 13,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              opacity: 0.5,
              marginBottom: 16,
            }}
          >
            Identity
          </legend>

          <div className="form-field" style={{ marginBottom: 16 }}>
            <label htmlFor="name">
              Name <span aria-hidden="true" style={{ color: "red" }}>*</span>
            </label>
            <input
              id="name"
              type="text"
              aria-describedby={errors.name ? "name-err" : undefined}
              {...register("name")}
            />
            {errors.name && (
              <span id="name-err" role="alert" className="field-error">
                {errors.name.message}
              </span>
            )}
          </div>

          <div className="form-field" style={{ marginBottom: 16 }}>
            <label htmlFor="title">
              Title <span aria-hidden="true" style={{ color: "red" }}>*</span>
            </label>
            <input
              id="title"
              type="text"
              aria-describedby={errors.title ? "title-err" : undefined}
              {...register("title")}
            />
            {errors.title && (
              <span id="title-err" role="alert" className="field-error">
                {errors.title.message}
              </span>
            )}
          </div>

          <div className="form-field" style={{ marginBottom: 16 }}>
            <label htmlFor="summary">
              Summary <span aria-hidden="true" style={{ color: "red" }}>*</span>
            </label>
            <input
              id="summary"
              type="text"
              maxLength={320}
              aria-describedby={errors.summary ? "summary-err" : undefined}
              {...register("summary")}
            />
            {errors.summary && (
              <span id="summary-err" role="alert" className="field-error">
                {errors.summary.message}
              </span>
            )}
          </div>

          <div className="form-field" style={{ marginBottom: 0 }}>
            <label htmlFor="description_markdown">Description (Markdown, optional)</label>
            <textarea
              id="description_markdown"
              rows={6}
              style={{ fontFamily: "monospace", fontSize: 13 }}
              {...register("description_markdown")}
            />
          </div>
        </fieldset>

        {/* ------------------------------------------------------------------ */}
        {/* Classification */}
        {/* ------------------------------------------------------------------ */}
        <fieldset style={{ border: "none", padding: 0, marginBottom: 32 }}>
          <legend
            style={{
              fontWeight: 600,
              fontSize: 13,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              opacity: 0.5,
              marginBottom: 16,
            }}
          >
            Classification
          </legend>

          {/* Category radio */}
          <div className="form-field" style={{ marginBottom: 16 }}>
            <span id="category-label" style={{ fontWeight: 500, display: "block", marginBottom: 8 }}>
              Category <span aria-hidden="true" style={{ color: "red" }}>*</span>
            </span>
            <Controller
              name="category"
              control={control}
              render={({ field }) => (
                <div role="radiogroup" aria-labelledby="category-label" style={{ display: "flex", gap: 24 }}>
                  {ALL_CATEGORIES.map((cat) => (
                    <label key={cat} style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
                      <input
                        type="radio"
                        value={cat}
                        checked={field.value === cat}
                        onChange={() => field.onChange(cat)}
                      />
                      {CATEGORIES[cat].label}
                    </label>
                  ))}
                </div>
              )}
            />
            {errors.category && (
              <span role="alert" className="field-error">
                {errors.category.message}
              </span>
            )}
          </div>

          {/* Type select — filtered by category */}
          <div className="form-field" style={{ marginBottom: 16 }}>
            <label htmlFor="type">
              Type <span aria-hidden="true" style={{ color: "red" }}>*</span>
            </label>
            <Controller
              name="type"
              control={control}
              render={({ field }) => (
                <select
                  id="type"
                  value={field.value}
                  onChange={(e) => field.onChange(e.target.value as AssetType)}
                  aria-describedby={errors.type ? "type-err" : undefined}
                >
                  {availableTypes.map((t) => (
                    <option key={t} value={t}>
                      {TYPES[t].label}
                    </option>
                  ))}
                </select>
              )}
            />
            {errors.type && (
              <span id="type-err" role="alert" className="field-error">
                {errors.type.message}
              </span>
            )}
          </div>

          {/* Tags */}
          <div className="form-field" style={{ marginBottom: 0 }}>
            <label htmlFor="tags_raw">Tags (comma-separated)</label>
            <input id="tags_raw" type="text" placeholder="e.g. typescript, llm, productivity" {...register("tags_raw")} />
          </div>
        </fieldset>

        {/* ------------------------------------------------------------------ */}
        {/* Metadata */}
        {/* ------------------------------------------------------------------ */}
        <fieldset style={{ border: "none", padding: 0, marginBottom: 32 }}>
          <legend
            style={{
              fontWeight: 600,
              fontSize: 13,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              opacity: 0.5,
              marginBottom: 16,
            }}
          >
            Metadata
          </legend>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 16 }}>
            <div className="form-field">
              <label htmlFor="version">Version</label>
              <input id="version" type="text" {...register("version")} />
              {errors.version && (
                <span role="alert" className="field-error">
                  {errors.version.message}
                </span>
              )}
            </div>
            <div className="form-field">
              <label htmlFor="license">License</label>
              <input id="license" type="text" {...register("license")} />
              {errors.license && (
                <span role="alert" className="field-error">
                  {errors.license.message}
                </span>
              )}
            </div>
          </div>

          <div className="form-field" style={{ marginBottom: 16 }}>
            <label htmlFor="language_raw">Languages (comma-separated)</label>
            <input id="language_raw" type="text" placeholder="e.g. Python, TypeScript" {...register("language_raw")} />
          </div>

          <div className="form-field" style={{ marginBottom: 0 }}>
            <label htmlFor="github">GitHub URL (optional)</label>
            <input id="github" type="text" placeholder="https://github.com/org/repo" {...register("github")} />
          </div>
        </fieldset>

        {/* ------------------------------------------------------------------ */}
        {/* Source */}
        {/* ------------------------------------------------------------------ */}
        <fieldset style={{ border: "none", padding: 0, marginBottom: 32 }}>
          <legend
            style={{
              fontWeight: 600,
              fontSize: 13,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              opacity: 0.5,
              marginBottom: 16,
            }}
          >
            Source
          </legend>

          <div className="form-field" style={{ marginBottom: 0 }}>
            <span id="source-label" style={{ fontWeight: 500, display: "block", marginBottom: 8 }}>
              Source type
            </span>
            <Controller
              name="source"
              control={control}
              render={({ field }) => (
                <div role="radiogroup" aria-labelledby="source-label" style={{ display: "flex", gap: 24 }}>
                  {(["github", "manual"] as const).map((src) => (
                    <label key={src} style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
                      <input
                        type="radio"
                        value={src}
                        checked={field.value === src}
                        onChange={() => field.onChange(src)}
                      />
                      {src === "github" ? "GitHub (sync from repo)" : "Manual entry"}
                    </label>
                  ))}
                </div>
              )}
            />
          </div>
        </fieldset>

        {/* ------------------------------------------------------------------ */}
        {/* Advanced — install JSON */}
        {/* ------------------------------------------------------------------ */}
        <div style={{ marginBottom: 32 }}>
          <button
            type="button"
            onClick={() => setShowInstall((v) => !v)}
            style={{
              background: "none",
              border: "none",
              cursor: "pointer",
              fontSize: 13,
              fontWeight: 600,
              letterSpacing: "0.04em",
              opacity: 0.6,
              padding: 0,
              display: "flex",
              alignItems: "center",
              gap: 6,
            }}
            aria-expanded={showInstall}
          >
            {showInstall ? "▼" : "▶"} Advanced: install spec (JSON)
          </button>
          {showInstall && (
            <div className="form-field" style={{ marginTop: 12 }}>
              <label htmlFor="install_json">Install JSON</label>
              <textarea
                id="install_json"
                rows={8}
                style={{ fontFamily: "monospace", fontSize: 12 }}
                placeholder={'{\n  "cli": { "cmd": "claude skills install my-skill" }\n}'}
                aria-describedby={errors.install_json ? "install-err" : undefined}
                {...register("install_json")}
              />
              {errors.install_json && (
                <span id="install-err" role="alert" className="field-error">
                  {errors.install_json.message}
                </span>
              )}
            </div>
          )}
        </div>

        {/* ------------------------------------------------------------------ */}
        {/* Submit */}
        {/* ------------------------------------------------------------------ */}
        <button
          type="submit"
          className="btn btn-primary"
          disabled={isSubmitting}
          style={{ minWidth: 160 }}
        >
          {isSubmitting ? "Publishing…" : "Publish asset"}
        </button>
      </form>
    </div>
  );
}
