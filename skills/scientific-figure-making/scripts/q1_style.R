# Q1 Scientific Figure Style & Helper Library for R (q1_style.R)
#
# Mirrors scripts/q1_style.py presets for ggplot2 + patchwork:
#   1. "sophie_tw4"     - Tailwind v4 OKLCH 400-fill / 600-stroke system (default)
#   2. "nature_npg"     - Nature Publishing Group (NPG) compact inward-tick style
#   3. "elsevier_jece"  - Classic Elsevier Q1 4-sided boxed frame, outward ticks
#   4. "figures4papers" - Bold high-contrast bar/trend style
#
# CLI usage:
#   Rscript q1_style.R --list-presets
#   Rscript q1_style.R --demo <output_dir> [--preset sophie_tw4]

suppressPackageStartupMessages({
  library(ggplot2)
  library(scales)
})

# ---------------------------------------------------------------------------
# 1. Palettes (exact hex parity with scripts/q1_style.py)
# ---------------------------------------------------------------------------

SOPHIE_TW4_PALETTE <- list(
  blue    = c(fill = "#60A5FA", stroke = "#2563EB", dark = "#1D4ED8", bg = "#EFF6FF"),
  emerald = c(fill = "#34D399", stroke = "#059669", dark = "#047857", bg = "#ECFDF5"),
  rose    = c(fill = "#FB7185", stroke = "#E11D48", dark = "#BE123C", bg = "#FFF1F2"),
  amber   = c(fill = "#FBBF24", stroke = "#D97706", dark = "#B45309", bg = "#FFFBEB"),
  violet  = c(fill = "#A78BFA", stroke = "#7C3AED", dark = "#6D28D9", bg = "#F5F3FF"),
  cyan    = c(fill = "#22D3EE", stroke = "#0891B2", dark = "#0E7490", bg = "#ECFEFF"),
  slate   = c(fill = "#94A3B8", stroke = "#475569", dark = "#1E293B", bg = "#F8FAFC"),
  neutral = c(fill = "#A3A3A3", stroke = "#525252", dark = "#262626", bg = "#FAFAFA"),
  red     = c(fill = "#F87171", stroke = "#DC2626", dark = "#991B1B", bg = "#FEF2F2"),
  teal    = c(fill = "#2DD4BF", stroke = "#0D9488", dark = "#115E59", bg = "#F0FDFA"),
  indigo  = c(fill = "#818CF8", stroke = "#4F46E5", dark = "#3730A3", bg = "#EEF2FF")
)

NPG_PALETTE <- c(
  red     = "#E64B35",
  cyan    = "#4DBBD5",
  green   = "#00A087",
  blue    = "#3C5488",
  orange  = "#F39B7F",
  slate   = "#8491B4",
  mint    = "#91D1C2",
  crimson = "#DC0000",
  brown   = "#7E6148",
  ochre   = "#B09C85"
)

ELSEVIER_PALETTE <- c(
  navy     = "#1B365D",
  teal     = "#008080",
  crimson  = "#C0392B",
  amber    = "#D68910",
  purple   = "#6C3483",
  charcoal = "#2C3E50",
  grey     = "#7F8C8D"
)

FIGURES4PAPERS_PALETTE <- c(
  blue_main      = "#0F4D92",
  blue_secondary = "#3775BA",
  green_1        = "#DDF3DE",
  green_2        = "#AADCA9",
  green_3        = "#8BCF8B",
  red_1          = "#F6CFCB",
  red_2          = "#E9A6A1",
  red_strong     = "#B64342",
  neutral        = "#CFCECE",
  highlight      = "#FFD700",
  teal           = "#42949E",
  violet         = "#9A4D8E"
)

SOPHIE_DEFAULT_ORDER <- c("blue", "emerald", "rose", "amber", "violet", "cyan", "teal", "indigo", "slate")

q1_palette <- function(preset = "sophie_tw4", role = "stroke", hues = NULL) {
  if (preset == "sophie_tw4") {
    keys <- if (is.null(hues)) SOPHIE_DEFAULT_ORDER else hues
    vals <- vapply(keys, function(k) SOPHIE_TW4_PALETTE[[k]][[role]], character(1))
    return(unname(vals))
  }
  if (preset == "nature_npg") return(unname(NPG_PALETTE))
  if (preset == "elsevier_jece") return(unname(ELSEVIER_PALETTE))
  if (preset == "figures4papers") return(unname(FIGURES4PAPERS_PALETTE))
  stop("Unknown preset '", preset, "'. Choose from: sophie_tw4, nature_npg, elsevier_jece, figures4papers.")
}

scale_color_q1 <- function(preset = "sophie_tw4", role = "stroke", hues = NULL, ...) {
  scale_color_manual(values = q1_palette(preset, role = role, hues = hues), ...)
}

scale_fill_q1 <- function(preset = "sophie_tw4", role = "fill", hues = NULL, ...) {
  scale_fill_manual(values = q1_palette(preset, role = role, hues = hues), ...)
}

# ---------------------------------------------------------------------------
# 2. Publication Themes
# ---------------------------------------------------------------------------

theme_q1 <- function(preset = "sophie_tw4", base_size = 9.5, base_family = "sans") {
  if (preset == "sophie_tw4") {
    theme_classic(base_size = base_size, base_family = base_family) +
      theme(
        text              = element_text(color = "#0F172A"),
        axis.title        = element_text(size = base_size + 0.5, face = "bold", color = "#0F172A"),
        axis.text         = element_text(size = base_size - 0.5, color = "#334155"),
        axis.line         = element_line(color = "#334155", linewidth = 0.55),
        axis.ticks        = element_line(color = "#334155", linewidth = 0.5),
        axis.ticks.length = unit(3, "pt"),
        panel.grid.major  = element_line(color = "#E2E8F0", linewidth = 0.35),
        panel.grid.minor  = element_blank(),
        plot.title        = element_text(size = base_size + 1, face = "bold", color = "#0F172A", hjust = 0),
        plot.subtitle     = element_text(size = base_size - 0.5, color = "#475569", hjust = 0),
        strip.background  = element_rect(fill = "#F8FAFC", color = "#CBD5E1", linewidth = 0.5),
        strip.text        = element_text(size = base_size - 0.5, face = "bold", color = "#0F172A"),
        legend.background = element_rect(fill = "#FFFFFF", color = "#CBD5E1", linewidth = 0.4),
        legend.key        = element_rect(fill = NA, color = NA),
        legend.title      = element_text(size = base_size - 0.5, face = "bold", color = "#0F172A"),
        legend.text       = element_text(size = base_size - 1, color = "#334155"),
        plot.margin       = margin(6, 8, 6, 6)
      )
  } else if (preset == "nature_npg") {
    theme_bw(base_size = base_size, base_family = base_family) +
      theme(
        panel.grid        = element_blank(),
        panel.border      = element_rect(color = "#111827", linewidth = 0.55, fill = NA),
        axis.ticks        = element_line(color = "#111827", linewidth = 0.45),
        axis.ticks.length = unit(-3, "pt"),
        axis.text.x       = element_text(margin = margin(t = 5)),
        axis.text.y       = element_text(margin = margin(r = 5)),
        axis.title        = element_text(size = base_size, face = "bold", color = "#111827"),
        axis.text         = element_text(size = base_size - 1, color = "#111827"),
        legend.background = element_blank(),
        legend.key        = element_blank(),
        plot.margin       = margin(6, 8, 6, 6)
      )
  } else if (preset == "elsevier_jece") {
    theme_bw(base_size = base_size, base_family = base_family) +
      theme(
        panel.grid.major  = element_line(color = "#E5E7EB", linewidth = 0.3, linetype = "dashed"),
        panel.grid.minor  = element_blank(),
        panel.border      = element_rect(color = "#111827", linewidth = 0.7, fill = NA),
        axis.ticks        = element_line(color = "#111827", linewidth = 0.55),
        axis.ticks.length = unit(3.5, "pt"),
        axis.title        = element_text(size = base_size + 0.5, face = "bold", color = "#111827"),
        axis.text         = element_text(size = base_size - 0.5, color = "#111827"),
        legend.background = element_rect(fill = "#FFFFFF", color = "#9CA3AF", linewidth = 0.4),
        plot.margin       = margin(6, 8, 6, 6)
      )
  } else if (preset == "figures4papers") {
    theme_classic(base_size = max(base_size, 11), base_family = base_family) +
      theme(
        axis.line         = element_line(color = "#111827", linewidth = 1.0),
        axis.ticks        = element_line(color = "#111827", linewidth = 0.9),
        axis.title        = element_text(face = "bold", color = "#111827"),
        panel.grid.major.y = element_line(color = "#E5E7EB", linewidth = 0.4),
        legend.background = element_blank(),
        plot.margin       = margin(8, 10, 8, 8)
      )
  } else {
    stop("Unknown preset '", preset, "'.")
  }
}

q1_patchwork_annotation <- function(tag_levels = "a", prefix = "(", suffix = ")") {
  if (!requireNamespace("patchwork", quietly = TRUE)) {
    stop("Package 'patchwork' is required for multi-panel annotations.")
  }
  patchwork::plot_annotation(
    tag_levels = tag_levels,
    tag_prefix = prefix,
    tag_suffix = suffix,
    theme = theme(
      plot.tag = element_text(face = "bold", size = 10.5, color = "#0F172A")
    )
  )
}

# ---------------------------------------------------------------------------
# 3. Lossless Vector + 300-DPI Raster Export
# ---------------------------------------------------------------------------

save_q1_r <- function(
    plot,
    stem,
    width_mm = 170,
    height_mm = 105,
    formats = c("pdf", "svg", "png"),
    dpi = 300,
    bg = "white",
    write_manifest = TRUE
) {
  out_dir <- dirname(stem)
  if (!dir.exists(out_dir)) dir.create(out_dir, recursive = TRUE)

  saved <- list()

  for (fmt in tolower(formats)) {
    path <- paste0(stem, ".", fmt)
    if (fmt == "pdf") {
      dev <- if (isTRUE(capabilities("cairo"))) grDevices::cairo_pdf else grDevices::pdf
      ggsave(path, plot = plot, width = width_mm, height = height_mm, units = "mm", device = dev, bg = bg)
    } else if (fmt == "svg") {
      if (requireNamespace("svglite", quietly = TRUE)) {
        ggsave(path, plot = plot, width = width_mm, height = height_mm, units = "mm", device = svglite::svglite, bg = bg)
      } else {
        ggsave(path, plot = plot, width = width_mm, height = height_mm, units = "mm", device = grDevices::svg, bg = bg)
      }
    } else if (fmt == "png") {
      if (requireNamespace("ragg", quietly = TRUE)) {
        ggsave(path, plot = plot, width = width_mm, height = height_mm, units = "mm", dpi = dpi, device = ragg::agg_png, bg = bg)
      } else {
        ggsave(path, plot = plot, width = width_mm, height = height_mm, units = "mm", dpi = dpi, bg = bg)
      }
    } else if (fmt == "tiff") {
      if (requireNamespace("ragg", quietly = TRUE)) {
        ggsave(path, plot = plot, width = width_mm, height = height_mm, units = "mm", dpi = dpi, device = ragg::agg_tiff, compression = "lzw", bg = bg)
      } else {
        ggsave(path, plot = plot, width = width_mm, height = height_mm, units = "mm", dpi = dpi, compression = "lzw", bg = bg)
      }
    } else {
      stop("Unsupported format: ", fmt)
    }
    saved[[fmt]] <- list(path = normalizePath(path, winslash = "/"), bytes = file.info(path)$size)
  }

  if (isTRUE(write_manifest) && requireNamespace("jsonlite", quietly = TRUE)) {
    manifest <- list(
      engine = "R/ggplot2",
      r_version = R.version.string,
      ggplot2_version = as.character(packageVersion("ggplot2")),
      width_mm = width_mm,
      height_mm = height_mm,
      dpi = dpi,
      cairo_pdf = isTRUE(capabilities("cairo")),
      outputs = saved
    )
    jsonlite::write_json(manifest, paste0(stem, ".r_manifest.json"), auto_unbox = TRUE, pretty = TRUE)
  }

  invisible(saved)
}

# ---------------------------------------------------------------------------
# 4. Built-in CLI Demo & Self-Test
# ---------------------------------------------------------------------------

run_q1_demo <- function(out_dir, preset = "sophie_tw4") {
  suppressPackageStartupMessages({
    library(patchwork)
    library(dplyr)
  })
  set.seed(42)

  # Panel (a): Raincloud / boxplot + jittered group comparison with p-values
  df_a <- tibble::tibble(
    regime = factor(rep(c("Control", "SRT 20 d", "SRT 10 d", "Hybrid"), each = 24),
                    levels = c("Control", "SRT 20 d", "SRT 10 d", "Hybrid")),
    removal = c(
      rnorm(24, 78.2, 2.8),
      rnorm(24, 85.4, 2.4),
      rnorm(24, 89.1, 2.1),
      rnorm(24, 94.3, 1.6)
    )
  )

  p_a <- ggplot(df_a, aes(x = regime, y = removal, fill = regime, color = regime)) +
    geom_violin(alpha = 0.25, width = 0.72, linewidth = 0.45, trim = FALSE) +
    geom_boxplot(width = 0.22, outlier.shape = NA, alpha = 0.75, linewidth = 0.55) +
    geom_jitter(width = 0.08, size = 1.4, alpha = 0.8) +
    scale_fill_q1(preset, role = "fill", hues = c("slate", "blue", "teal", "emerald")) +
    scale_color_q1(preset, role = "stroke", hues = c("slate", "blue", "teal", "emerald")) +
    labs(x = "Operating regime", y = "COD removal (%)") +
    theme_q1(preset) +
    theme(legend.position = "none")

  if (requireNamespace("ggpubr", quietly = TRUE)) {
    p_a <- p_a + ggpubr::stat_compare_means(
      comparisons = list(c("Control", "SRT 20 d"), c("SRT 20 d", "Hybrid")),
      method = "wilcox.test", label = "p.signif", size = 3.0, tip.length = 0.015
    )
  }

  # Panel (b): Scatter + smooth fit + ggrepel extreme callouts
  df_b <- tibble::tibble(
    olr = runif(60, 0.5, 4.5),
    regime = rep(c("SRT 20 d", "Hybrid"), each = 30)
  ) |>
    mutate(
      tn_eff = ifelse(regime == "SRT 20 d", 4.2 + 1.85 * olr + rnorm(n(), 0, 0.65),
                      2.6 + 1.15 * olr + rnorm(n(), 0, 0.50)),
      label = ""
    )
  idx_max <- which.max(df_b$tn_eff)
  df_b$label[idx_max] <- sprintf("Peak: %.1f mg/L", df_b$tn_eff[idx_max])

  p_b <- ggplot(df_b, aes(x = olr, y = tn_eff, color = regime, fill = regime)) +
    geom_smooth(method = "lm", formula = y ~ x, alpha = 0.18, linewidth = 0.9) +
    geom_point(shape = 21, size = 2.1, stroke = 0.55, alpha = 0.9) +
    scale_color_q1(preset, role = "stroke", hues = c("blue", "rose")) +
    scale_fill_q1(preset, role = "fill", hues = c("blue", "rose")) +
    labs(x = expression(bold("OLR (kg COD m"^-3*" d"^-1*")")),
         y = expression(bold("Effluent TN (mg L"^-1*")")),
         color = "Regime", fill = "Regime") +
    theme_q1(preset) +
    theme(legend.position = c(0.22, 0.84))

  if (requireNamespace("ggrepel", quietly = TRUE)) {
    p_b <- p_b + ggrepel::geom_label_repel(
      data = df_b |> filter(label != ""),
      aes(label = label),
      size = 2.6, fontface = "bold", fill = "#FFF1F2", color = "#BE123C",
      box.padding = 0.35, min.segment.length = 0, show.legend = FALSE
    )
  }

  combined <- (p_a | p_b) +
    plot_layout(widths = c(1.05, 1)) +
    q1_patchwork_annotation(tag_levels = "a")

  stem <- file.path(out_dir, paste0("demo_r_", preset))
  res <- save_q1_r(combined, stem, width_mm = 175, height_mm = 82, formats = c("pdf", "svg", "png"), dpi = 300)
  cat("Saved R Q1 demo to:", stem, "\n")
  for (fmt in names(res)) {
    cat(sprintf("  %-4s -> %s (%d bytes)\n", toupper(fmt), res[[fmt]]$path, res[[fmt]]$bytes))
  }
  invisible(res)
}

# Execute CLI only when invoked directly via Rscript
if (sys.nframe() == 0) {
  args <- commandArgs(trailingOnly = TRUE)
  if ("--list-presets" %in% args) {
    cat("Available R Q1 presets: sophie_tw4, nature_npg, elsevier_jece, figures4papers\n")
  } else if ("--demo" %in% args) {
    idx <- which(args == "--demo")[1]
    out_dir <- if (length(args) >= idx + 1) args[idx + 1] else "."
    preset <- "sophie_tw4"
    if ("--preset" %in% args) {
      pidx <- which(args == "--preset")[1]
      if (length(args) >= pidx + 1) preset <- args[pidx + 1]
    }
    run_q1_demo(out_dir, preset = preset)
  }
}
