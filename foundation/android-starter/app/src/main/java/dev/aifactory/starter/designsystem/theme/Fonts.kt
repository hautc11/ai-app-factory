package dev.aifactory.starter.designsystem.theme

import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import dev.aifactory.starter.R

/**
 * Bundled theme fonts (offline-first: never downloadable fonts). Variable TTFs in res/font, one
 * [Font] per weight used by the type scale (400/500/600/700). Licenses: /licenses (SIL OFL 1.1).
 * init_project.py replaces the files when a product theme names other families.
 */
@OptIn(ExperimentalTextApi::class)
private fun variableFamily(resId: Int): FontFamily =
    FontFamily(
        listOf(400, 500, 600, 700).map { w ->
            Font(
                resId = resId,
                weight = FontWeight(w),
                variationSettings = FontVariation.Settings(FontVariation.weight(w)),
            )
        },
    )

/** Theme `typography.brand` (display, headline, titleLarge). */
val BrandFontFamily: FontFamily = variableFamily(R.font.manrope_variable) // starter:brand-font

/** Theme `typography.plain` (everything else). */
val PlainFontFamily: FontFamily = variableFamily(R.font.inter_variable) // starter:plain-font
