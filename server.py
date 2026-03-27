"""
Stats & R MCP Server
====================
An MCP server that provides Claude with a statistics knowledge base
and R library expertise for research projects.

Capabilities:
- Tools: statistical test selection, R code generation, assumption checking,
  effect size calculation, power analysis guidance, data exploration helpers
- Resources: statistical knowledge base, R package reference
- Prompts: research analysis workflows
"""

from mcp.server.fastmcp import FastMCP
import json
import math

# ─────────────────────────────────────────────
# Initialize the MCP server
# ─────────────────────────────────────────────
mcp = FastMCP("stats-r-research")

# ═══════════════════════════════════════════════
# KNOWLEDGE BASES
# ═══════════════════════════════════════════════

STATISTICAL_TESTS = {
    # ── Comparing means ──
    "independent_t_test": {
        "name": "Independent Samples t-Test",
        "category": "comparing_means",
        "purpose": "Compare means of two independent groups",
        "assumptions": [
            "Independence of observations",
            "Normal distribution in each group (or n > 30 per group)",
            "Homogeneity of variances (Levene's test)",
        ],
        "when_to_use": "Two independent groups, continuous outcome, comparing means",
        "r_function": "t.test(y ~ group, data = df, var.equal = TRUE)",
        "r_packages": ["stats (base)"],
        "effect_size": "Cohen's d — small: 0.2, medium: 0.5, large: 0.8",
        "nonparametric_alt": "Mann-Whitney U (Wilcoxon rank-sum)",
        "example": 't.test(score ~ treatment, data = df, var.equal = TRUE)\n# Welch\'s (unequal variance): t.test(score ~ treatment, data = df)',
    },
    "paired_t_test": {
        "name": "Paired Samples t-Test",
        "category": "comparing_means",
        "purpose": "Compare means of two related measurements (e.g., before/after)",
        "assumptions": [
            "Paired/matched observations",
            "Differences are normally distributed",
            "Continuous outcome variable",
        ],
        "when_to_use": "Two related measurements on same subjects, before-after designs",
        "r_function": "t.test(before, after, paired = TRUE)",
        "r_packages": ["stats (base)"],
        "effect_size": "Cohen's d for paired samples",
        "nonparametric_alt": "Wilcoxon signed-rank test",
        "example": "t.test(df$pre, df$post, paired = TRUE)",
    },
    "one_way_anova": {
        "name": "One-Way ANOVA",
        "category": "comparing_means",
        "purpose": "Compare means across three or more independent groups",
        "assumptions": [
            "Independence of observations",
            "Normal distribution in each group",
            "Homogeneity of variances",
        ],
        "when_to_use": "3+ independent groups, one factor, continuous outcome",
        "r_function": "aov(outcome ~ factor, data = df)",
        "r_packages": ["stats (base)", "car (for Type III SS)", "emmeans (post-hoc)"],
        "effect_size": "Eta-squared (η²) or partial η² — small: 0.01, medium: 0.06, large: 0.14",
        "nonparametric_alt": "Kruskal-Wallis test",
        "example": 'model <- aov(score ~ group, data = df)\nsummary(model)\nTukeyHSD(model)  # post-hoc pairwise comparisons',
    },
    "two_way_anova": {
        "name": "Two-Way ANOVA (Factorial)",
        "category": "comparing_means",
        "purpose": "Examine effects of two factors and their interaction on a continuous outcome",
        "assumptions": [
            "Independence of observations",
            "Normal distribution within each cell",
            "Homogeneity of variances across cells",
        ],
        "when_to_use": "Two categorical IVs, continuous DV, interested in interaction effects",
        "r_function": "aov(outcome ~ factor1 * factor2, data = df)",
        "r_packages": ["stats (base)", "car", "emmeans", "ggplot2 (interaction plots)"],
        "effect_size": "Partial eta-squared for each main effect and interaction",
        "nonparametric_alt": "Aligned Rank Transform (ARTool package)",
        "example": 'model <- aov(score ~ treatment * gender, data = df)\ncar::Anova(model, type = 3)\nemmeans::emmeans(model, pairwise ~ treatment | gender)',
    },
    "repeated_measures_anova": {
        "name": "Repeated Measures ANOVA",
        "category": "comparing_means",
        "purpose": "Compare means across 3+ time points or conditions (within-subjects)",
        "assumptions": [
            "Sphericity (Mauchly's test)",
            "Normality of differences",
            "No significant outliers",
        ],
        "when_to_use": "Same subjects measured at 3+ time points, within-subjects design",
        "r_function": "ezANOVA() or aov() with Error() term",
        "r_packages": ["ez", "afex", "rstatix", "emmeans"],
        "effect_size": "Generalized eta-squared",
        "nonparametric_alt": "Friedman test",
        "example": 'library(afex)\nmodel <- aov_ez("id", "score", df, within = "time")\nsummary(model)\nemmeans(model, pairwise ~ time)',
    },
    "welchs_t_test": {
        "name": "Welch's t-Test",
        "category": "comparing_means",
        "purpose": "Compare means when variances are unequal between groups",
        "assumptions": [
            "Independence of observations",
            "Approximate normality (robust with n > 30)",
        ],
        "when_to_use": "Two independent groups with unequal variances (default recommendation)",
        "r_function": "t.test(y ~ group, data = df)  # default is Welch's",
        "r_packages": ["stats (base)"],
        "effect_size": "Cohen's d with pooled or unpooled SD",
        "nonparametric_alt": "Mann-Whitney U test",
        "example": "t.test(score ~ group, data = df)  # Welch's is the R default",
    },
    # ── Correlation & association ──
    "pearson_correlation": {
        "name": "Pearson Correlation",
        "category": "correlation",
        "purpose": "Measure linear association between two continuous variables",
        "assumptions": [
            "Bivariate normality",
            "Linear relationship",
            "No significant outliers",
            "Continuous variables",
        ],
        "when_to_use": "Two continuous variables, interested in strength/direction of linear relationship",
        "r_function": "cor.test(x, y, method = 'pearson')",
        "r_packages": ["stats (base)", "Hmisc (correlation matrices)", "corrplot"],
        "effect_size": "r itself — small: 0.1, medium: 0.3, large: 0.5",
        "nonparametric_alt": "Spearman rank correlation",
        "example": 'cor.test(df$x, df$y)\n# Correlation matrix:\nHmisc::rcorr(as.matrix(df[, vars]))',
    },
    "spearman_correlation": {
        "name": "Spearman Rank Correlation",
        "category": "correlation",
        "purpose": "Measure monotonic association between two variables (ordinal or non-normal)",
        "assumptions": [
            "Monotonic relationship",
            "Ordinal or continuous data",
        ],
        "when_to_use": "Non-normal data, ordinal variables, or non-linear but monotonic relationships",
        "r_function": "cor.test(x, y, method = 'spearman')",
        "r_packages": ["stats (base)"],
        "effect_size": "rho (ρ) — interpreted like Pearson's r",
        "nonparametric_alt": "Kendall's tau (for small samples or many ties)",
        "example": "cor.test(df$x, df$y, method = 'spearman')",
    },
    "chi_square_independence": {
        "name": "Chi-Square Test of Independence",
        "category": "categorical",
        "purpose": "Test association between two categorical variables",
        "assumptions": [
            "Independence of observations",
            "Expected cell frequencies ≥ 5 (80% of cells)",
            "Categorical/nominal variables",
        ],
        "when_to_use": "Two categorical variables, testing if they are associated",
        "r_function": "chisq.test(table(x, y))",
        "r_packages": ["stats (base)", "vcd (visualization)", "rcompanion (effect size)"],
        "effect_size": "Cramér's V — small: 0.1, medium: 0.3, large: 0.5",
        "nonparametric_alt": "Fisher's exact test (small samples)",
        "example": 'tbl <- table(df$var1, df$var2)\nchisq.test(tbl)\n# If expected counts < 5:\nfisher.test(tbl)',
    },
    # ── Regression ──
    "linear_regression": {
        "name": "Linear Regression (OLS)",
        "category": "regression",
        "purpose": "Model relationship between continuous outcome and one or more predictors",
        "assumptions": [
            "Linearity",
            "Independence of residuals",
            "Homoscedasticity (constant variance of residuals)",
            "Normality of residuals",
            "No multicollinearity (for multiple regression)",
        ],
        "when_to_use": "Continuous DV, one or more IVs (continuous or categorical), prediction or explanation",
        "r_function": "lm(outcome ~ predictor1 + predictor2, data = df)",
        "r_packages": ["stats (base)", "car (diagnostics)", "broom (tidy output)", "performance (checks)"],
        "effect_size": "R² (variance explained), f² — small: 0.02, medium: 0.15, large: 0.35",
        "nonparametric_alt": "Robust regression (MASS::rlm) or quantile regression (quantreg)",
        "example": 'model <- lm(outcome ~ pred1 + pred2 + pred3, data = df)\nsummary(model)\ncar::vif(model)  # check multicollinearity\nperformance::check_model(model)  # visual diagnostics',
    },
    "multiple_regression": {
        "name": "Multiple Linear Regression",
        "category": "regression",
        "purpose": "Model a continuous outcome from multiple predictors, controlling for covariates",
        "assumptions": [
            "Linearity between each IV and the DV",
            "Independence of residuals",
            "Homoscedasticity",
            "Normality of residuals",
            "No perfect multicollinearity (VIF < 5–10)",
            "No influential outliers (Cook's D < 1)",
        ],
        "when_to_use": "Continuous DV, multiple predictors, need to control for confounders",
        "r_function": "lm(y ~ x1 + x2 + x3, data = df)",
        "r_packages": ["stats", "car", "broom", "performance", "ggfortify"],
        "effect_size": "Adjusted R², f² for overall model and individual predictors",
        "nonparametric_alt": "Robust regression, or consider GLM",
        "example": 'model <- lm(y ~ x1 + x2 + x3, data = df)\nsummary(model)\nconfint(model)\ncar::vif(model)\nperformance::check_model(model)',
    },
    "logistic_regression": {
        "name": "Logistic Regression",
        "category": "regression",
        "purpose": "Model binary outcome (0/1) from predictors",
        "assumptions": [
            "Binary dependent variable",
            "Independence of observations",
            "No multicollinearity",
            "Linearity of log-odds (logit) and continuous predictors",
            "Adequate sample size (≥ 10 events per predictor)",
        ],
        "when_to_use": "Binary outcome (yes/no, pass/fail), predicting probability of an event",
        "r_function": "glm(outcome ~ predictors, data = df, family = binomial)",
        "r_packages": ["stats (base)", "broom", "pROC (ROC curves)", "caret (model evaluation)"],
        "effect_size": "Odds ratios (exp(coef)), Nagelkerke R², AUC",
        "nonparametric_alt": "Random forest classification, or exact logistic regression (elrm)",
        "example": 'model <- glm(outcome ~ pred1 + pred2, data = df, family = binomial)\nsummary(model)\nexp(coef(model))  # odds ratios\nexp(confint(model))  # CI for odds ratios\n\nlibrary(pROC)\nroc_obj <- roc(df$outcome, predict(model, type = "response"))\nauc(roc_obj)',
    },
    "ordinal_regression": {
        "name": "Ordinal Logistic Regression",
        "category": "regression",
        "purpose": "Model ordered categorical outcome (e.g., Likert scale) from predictors",
        "assumptions": [
            "Ordinal dependent variable",
            "Proportional odds assumption",
            "No multicollinearity",
            "Adequate sample size",
        ],
        "when_to_use": "Ordered categorical DV (e.g., low/medium/high, Likert ratings)",
        "r_function": "MASS::polr(outcome ~ predictors, data = df)",
        "r_packages": ["MASS", "ordinal (clm)", "brant (test proportional odds)"],
        "effect_size": "Odds ratios, McFadden's R²",
        "nonparametric_alt": "Multinomial logistic regression (nnet::multinom) if proportional odds violated",
        "example": 'library(MASS)\nmodel <- polr(rating ~ pred1 + pred2, data = df, Hess = TRUE)\nsummary(model)\n# Test proportional odds assumption:\nbrant::brant(model)',
    },
    "poisson_regression": {
        "name": "Poisson Regression",
        "category": "regression",
        "purpose": "Model count data (events in a fixed period/area)",
        "assumptions": [
            "Count/discrete outcome ≥ 0",
            "Mean equals variance (equidispersion)",
            "Independence of observations",
            "Log-linear relationship",
        ],
        "when_to_use": "Count DV (number of events), rate data with exposure/offset",
        "r_function": "glm(count ~ predictors, data = df, family = poisson)",
        "r_packages": ["stats (base)", "MASS (negative binomial)", "AER (dispersion test)"],
        "effect_size": "Incidence rate ratios (exp(coef))",
        "nonparametric_alt": "Negative binomial regression (for overdispersion)",
        "example": 'model <- glm(count ~ pred1 + pred2, data = df, family = poisson)\nsummary(model)\nAER::dispersiontest(model)  # check for overdispersion\n# If overdispersed:\nmodel_nb <- MASS::glm.nb(count ~ pred1 + pred2, data = df)',
    },
    # ── Non-parametric ──
    "wilcoxon_signed_rank": {
        "name": "Wilcoxon Signed-Rank Test",
        "category": "nonparametric",
        "purpose": "Compare two related/paired groups when data is non-normal",
        "assumptions": [
            "Paired/matched observations",
            "Ordinal or continuous outcome",
            "Symmetric distribution of differences",
        ],
        "when_to_use": "Paired data, non-normal differences, ordinal outcome — nonparametric alternative to paired t-test",
        "r_function": "wilcox.test(before, after, paired = TRUE)",
        "r_packages": ["stats (base)", "rstatix", "coin (exact tests)"],
        "effect_size": "r = Z / √N — small: 0.1, medium: 0.3, large: 0.5",
        "nonparametric_alt": "This IS the nonparametric test",
        "example": "wilcox.test(df$pre, df$post, paired = TRUE, exact = FALSE)",
    },
    "mann_whitney": {
        "name": "Mann-Whitney U Test (Wilcoxon Rank-Sum)",
        "category": "nonparametric",
        "purpose": "Compare distributions of two independent groups",
        "assumptions": [
            "Independence of observations",
            "Ordinal or continuous outcome",
            "Similar distribution shapes (for median comparison interpretation)",
        ],
        "when_to_use": "Two independent groups, non-normal data, ordinal outcome",
        "r_function": "wilcox.test(y ~ group, data = df)",
        "r_packages": ["stats (base)", "rstatix", "coin (exact tests)"],
        "effect_size": "r = Z / √N — small: 0.1, medium: 0.3, large: 0.5",
        "nonparametric_alt": "This IS the nonparametric test",
        "example": "wilcox.test(score ~ group, data = df, exact = FALSE)",
    },
    "kruskal_wallis": {
        "name": "Kruskal-Wallis Test",
        "category": "nonparametric",
        "purpose": "Compare distributions across 3+ independent groups",
        "assumptions": [
            "Independence of observations",
            "Ordinal or continuous outcome",
            "Similar distribution shapes across groups",
        ],
        "when_to_use": "3+ independent groups, non-normal data or ordinal outcome",
        "r_function": "kruskal.test(y ~ group, data = df)",
        "r_packages": ["stats (base)", "FSA (Dunn's test for post-hoc)", "rstatix"],
        "effect_size": "Epsilon-squared (ε²)",
        "nonparametric_alt": "This IS the nonparametric test",
        "example": 'kruskal.test(score ~ group, data = df)\n# Post-hoc:\nFSA::dunnTest(score ~ group, data = df, method = "bh")',
    },
    "friedman_test": {
        "name": "Friedman Test",
        "category": "nonparametric",
        "purpose": "Compare distributions across 3+ related groups (repeated measures)",
        "assumptions": [
            "Repeated measures / matched groups",
            "Ordinal or continuous outcome",
            "Same subjects in all conditions",
        ],
        "when_to_use": "Repeated measures with 3+ conditions, non-normal data",
        "r_function": "friedman.test(y ~ condition | subject, data = df)",
        "r_packages": ["stats (base)", "PMCMRplus (post-hoc Nemenyi)"],
        "effect_size": "Kendall's W",
        "nonparametric_alt": "This IS the nonparametric test",
        "example": 'friedman.test(score ~ time | id, data = df)\n# Post-hoc:\nPMCMRplus::frdAllPairsNemenyiTest(score ~ time | id, data = df)',
    },
    # ── Mixed models ──
    "linear_mixed_model": {
        "name": "Linear Mixed-Effects Model",
        "category": "mixed_models",
        "purpose": "Model continuous outcome with both fixed and random effects (hierarchical/nested data)",
        "assumptions": [
            "Normality of residuals",
            "Homoscedasticity",
            "Normality of random effects",
            "Independence at the highest level of nesting",
        ],
        "when_to_use": "Nested/hierarchical data (students in schools, repeated measures), need random intercepts/slopes",
        "r_function": "lmer(outcome ~ fixed_effects + (1 | random_effect), data = df)",
        "r_packages": ["lme4", "lmerTest (p-values)", "emmeans", "performance", "MuMIn (R²)"],
        "effect_size": "Marginal R² (fixed effects) and Conditional R² (fixed + random)",
        "nonparametric_alt": "Generalized estimating equations (GEE) via gee/geepack",
        "example": 'library(lme4); library(lmerTest)\nmodel <- lmer(score ~ treatment * time + (1 + time | subject), data = df)\nsummary(model)\nMuMIn::r.squaredGLMM(model)\nemmeans(model, pairwise ~ treatment | time)',
    },
    "glmm": {
        "name": "Generalized Linear Mixed Model (GLMM)",
        "category": "mixed_models",
        "purpose": "Mixed model for non-normal outcomes (binary, count, etc.)",
        "assumptions": [
            "Appropriate distribution family for outcome",
            "Correct link function",
            "Independence at highest nesting level",
            "Normality of random effects",
        ],
        "when_to_use": "Non-normal DV (binary, count) with nested/hierarchical structure",
        "r_function": "glmer(outcome ~ fixed + (1 | group), data = df, family = binomial)",
        "r_packages": ["lme4", "glmmTMB (zero-inflation)", "DHARMa (diagnostics)"],
        "effect_size": "Odds ratios for binary, IRR for Poisson; marginal/conditional R²",
        "nonparametric_alt": "Bayesian GLMMs (brms)",
        "example": 'library(lme4)\nmodel <- glmer(pass ~ treatment + (1 | school), data = df, family = binomial)\nsummary(model)\nexp(fixef(model))  # odds ratios',
    },
    # ── Survival analysis ──
    "cox_regression": {
        "name": "Cox Proportional Hazards Regression",
        "category": "survival",
        "purpose": "Model time-to-event data with covariates",
        "assumptions": [
            "Proportional hazards (Schoenfeld test)",
            "Independence of observations",
            "Non-informative censoring",
            "Log-linearity for continuous predictors",
        ],
        "when_to_use": "Time-to-event data with censoring, want to estimate hazard ratios",
        "r_function": "coxph(Surv(time, event) ~ predictors, data = df)",
        "r_packages": ["survival", "survminer (ggsurvplot)", "ggsurvfit"],
        "effect_size": "Hazard ratios (exp(coef)), concordance index",
        "nonparametric_alt": "Kaplan-Meier (descriptive), log-rank test (2 groups)",
        "example": 'library(survival); library(survminer)\nmodel <- coxph(Surv(time, status) ~ treatment + age, data = df)\nsummary(model)\ncox.zph(model)  # test proportional hazards\nggsurvplot(survfit(model), data = df)',
    },
    "kaplan_meier": {
        "name": "Kaplan-Meier Estimator & Log-Rank Test",
        "category": "survival",
        "purpose": "Estimate survival curves and compare between groups",
        "assumptions": [
            "Non-informative censoring",
            "Independence of observations",
        ],
        "when_to_use": "Descriptive survival analysis, comparing survival between 2+ groups",
        "r_function": "survfit(Surv(time, event) ~ group, data = df)",
        "r_packages": ["survival", "survminer", "ggsurvfit"],
        "effect_size": "Median survival times, hazard ratio from log-rank",
        "nonparametric_alt": "This IS nonparametric",
        "example": 'library(survival); library(survminer)\nfit <- survfit(Surv(time, status) ~ group, data = df)\nggsurvplot(fit, pval = TRUE, risk.table = TRUE)\nsurvdiff(Surv(time, status) ~ group, data = df)  # log-rank test',
    },
    # ── Multivariate ──
    "pca": {
        "name": "Principal Component Analysis (PCA)",
        "category": "multivariate",
        "purpose": "Reduce dimensionality, identify latent factors in continuous data",
        "assumptions": [
            "Continuous variables",
            "Linear relationships between variables",
            "Adequate sample size (n > 5 per variable)",
            "KMO > 0.6, Bartlett's test significant",
        ],
        "when_to_use": "Many correlated continuous variables, want to reduce dimensions or find structure",
        "r_function": "prcomp(data, scale. = TRUE)",
        "r_packages": ["stats (base)", "factoextra (visualization)", "psych (parallel analysis)"],
        "effect_size": "Variance explained per component",
        "nonparametric_alt": "Kernel PCA (kernlab)",
        "example": 'pca <- prcomp(df[, vars], scale. = TRUE)\nsummary(pca)\nfactoextra::fviz_screeplot(pca)\nfactoextra::fviz_pca_biplot(pca)',
    },
    "factor_analysis": {
        "name": "Exploratory Factor Analysis (EFA)",
        "category": "multivariate",
        "purpose": "Identify underlying latent constructs from observed variables (e.g., survey scales)",
        "assumptions": [
            "Continuous or ordinal variables",
            "Adequate sample size (n > 5–10 per variable)",
            "Some correlation among variables",
            "KMO > 0.6, significant Bartlett's test",
        ],
        "when_to_use": "Scale development, identifying latent constructs, survey validation",
        "r_function": "psych::fa(data, nfactors, rotate = 'oblimin')",
        "r_packages": ["psych", "GPArotation", "nFactors", "lavaan (CFA)"],
        "effect_size": "Factor loadings, variance accounted for",
        "nonparametric_alt": "Polychoric correlations with fa() for ordinal data",
        "example": 'library(psych)\npsych::KMO(df[, items])\npsych::fa.parallel(df[, items])  # determine n factors\nresult <- fa(df[, items], nfactors = 3, rotate = "oblimin")\nprint(result, cut = 0.3)',
    },

    # ── Additional tests ──
    "fishers_exact_test": {
        "name": "Fisher's Exact Test",
        "category": "categorical",
        "purpose": "Test association between two categorical variables when expected cell counts are small (< 5)",
        "assumptions": [
            "Independence of observations",
            "Categorical variables (nominal)",
            "Fixed marginal totals (in classical formulation)",
        ],
        "when_to_use": "Use instead of chi-square when any expected cell count < 5, or with small total sample sizes. Works for 2x2 and RxC tables.",
        "r_function": "fisher.test(table(x, y))",
        "r_packages": ["stats (base)"],
        "effect_size": "Odds ratio (for 2x2 tables); Cramér's V for larger tables",
        "nonparametric_alt": "This IS the exact test — no further nonparametric alternative needed",
        "example": "tab <- table(df$group, df$outcome)\nfisher.test(tab)\n# For larger tables, use simulate.p.value\nfisher.test(tab, simulate.p.value = TRUE, B = 10000)",
    },
    "negative_binomial_regression": {
        "name": "Negative Binomial Regression",
        "category": "regression",
        "purpose": "Model overdispersed count data where variance exceeds the mean",
        "assumptions": [
            "Observations are independent",
            "Outcome is a count variable",
            "Overdispersion present (variance > mean)",
            "Linear relationship between predictors and log of outcome",
            "No excessive zero counts (otherwise use zero-inflated model)",
        ],
        "when_to_use": "Use when Poisson regression shows overdispersion (dispersion test significant, or residual deviance >> residual df). Common in ecological counts, healthcare utilization, accident data.",
        "r_function": "MASS::glm.nb(count ~ predictors, data = df)",
        "r_packages": ["MASS", "lmtest", "performance"],
        "effect_size": "Incidence Rate Ratios: exp(coef(model))",
        "nonparametric_alt": "Zero-inflated negative binomial (pscl::zeroinfl) if excess zeros",
        "example": "library(MASS)\nmodel_pois <- glm(count ~ x1 + x2, family = poisson, data = df)\nAER::dispersiontest(model_pois)  # test overdispersion\nmodel_nb <- glm.nb(count ~ x1 + x2, data = df)\nsummary(model_nb)\nexp(coef(model_nb))  # incidence rate ratios\nexp(confint(model_nb))",
    },
    "manova": {
        "name": "Multivariate Analysis of Variance (MANOVA)",
        "category": "multivariate",
        "purpose": "Compare means across groups on multiple dependent variables simultaneously",
        "assumptions": [
            "Multivariate normality (each group)",
            "Homogeneity of covariance matrices (Box's M test)",
            "Independence of observations",
            "No severe multicollinearity among DVs",
            "Adequate sample size (n per group > number of DVs)",
        ],
        "when_to_use": "Use when you have 2+ continuous dependent variables measured on the same subjects and want to test group differences while accounting for correlations among DVs. Protects against inflated Type I error from multiple separate ANOVAs.",
        "r_function": "manova(cbind(y1, y2, y3) ~ group, data = df)",
        "r_packages": ["stats (base)", "car", "heplots"],
        "effect_size": "Pillai's trace, Wilks' lambda, partial eta-squared per DV",
        "nonparametric_alt": "Permutation MANOVA via vegan::adonis2()",
        "example": "model <- manova(cbind(dv1, dv2, dv3) ~ group, data = df)\nsummary(model, test = \"Pillai\")  # or \"Wilks\", \"Hotelling-Lawley\", \"Roy\"\n# Follow-up univariate ANOVAs\nsummary.aov(model)\n# Effect sizes\nlibrary(effectsize)\neta_squared(model)",
    },
    "ancova": {
        "name": "Analysis of Covariance (ANCOVA)",
        "category": "comparing_means",
        "purpose": "Compare group means on a continuous outcome while controlling for one or more continuous covariates",
        "assumptions": [
            "Independence of observations",
            "Normality of residuals",
            "Homogeneity of variances across groups",
            "Homogeneity of regression slopes (no covariate × group interaction)",
            "Linear relationship between covariate and outcome within each group",
            "Covariate measured without error (ideally)",
        ],
        "when_to_use": "Use when comparing groups (e.g., treatment vs control) while statistically controlling for a continuous confound or baseline measure. Common in pre-post designs, RCTs with baseline differences.",
        "r_function": "car::Anova(lm(outcome ~ covariate + group, data = df), type = 3)",
        "r_packages": ["stats (base)", "car", "emmeans"],
        "effect_size": "Partial eta-squared; adjusted means via emmeans",
        "nonparametric_alt": "Quade test or rank-based ANCOVA",
        "example": "# Check homogeneity of regression slopes first\ninteraction_model <- lm(outcome ~ covariate * group, data = df)\nanova(interaction_model)  # interaction should be non-significant\n\n# Fit ANCOVA\nmodel <- lm(outcome ~ covariate + group, data = df)\ncar::Anova(model, type = 3)\n\n# Adjusted means\nlibrary(emmeans)\nemmeans(model, pairwise ~ group, adjust = \"bonferroni\")",
    },
    "welchs_anova": {
        "name": "Welch's ANOVA (One-Way)",
        "category": "comparing_means",
        "purpose": "Compare means across 3+ independent groups when variances are unequal",
        "assumptions": [
            "Independence of observations",
            "Continuous outcome variable",
            "Approximate normality within groups (robust with n > 30)",
            "Does NOT require equal variances (that's the point)",
        ],
        "when_to_use": "Use instead of classic one-way ANOVA when Levene's test is significant or group variances differ substantially. Default recommendation in many modern stats textbooks.",
        "r_function": "oneway.test(outcome ~ group, data = df, var.equal = FALSE)",
        "r_packages": ["stats (base)", "rstatix"],
        "effect_size": "Omega-squared or epsilon-squared (robust alternatives to eta-squared)",
        "nonparametric_alt": "Kruskal-Wallis test",
        "example": "# Test variance equality first\ncar::leveneTest(outcome ~ group, data = df)\n\n# Welch's ANOVA\noneway.test(outcome ~ group, data = df, var.equal = FALSE)\n\n# Games-Howell post-hoc (doesn't assume equal variances)\nlibrary(rstatix)\ndf %>% games_howell_test(outcome ~ group)",
    },
}

R_PACKAGES_DB = {
    "tidyverse": {
        "name": "tidyverse",
        "purpose": "Meta-package for data science: dplyr, ggplot2, tidyr, readr, purrr, stringr, forcats, tibble",
        "install": 'install.packages("tidyverse")',
        "key_functions": [
            "dplyr::filter(), select(), mutate(), summarise(), group_by()",
            "ggplot2::ggplot(), aes(), geom_*(), theme()",
            "tidyr::pivot_longer(), pivot_wider(), separate(), unite()",
            "readr::read_csv(), write_csv()",
        ],
        "use_case": "Almost every R project — data import, wrangling, visualization",
    },
    "ggplot2": {
        "name": "ggplot2",
        "purpose": "Grammar of graphics — build publication-quality plots layer by layer",
        "install": 'install.packages("ggplot2") # or via tidyverse',
        "key_functions": [
            "ggplot() + aes() — initialize plot with aesthetic mappings",
            "geom_point(), geom_line(), geom_bar(), geom_boxplot(), geom_histogram()",
            "facet_wrap(), facet_grid() — panel plots",
            "theme_minimal(), theme_classic(), theme_bw()",
            "labs(), scale_*(), coord_*()",
        ],
        "use_case": "All data visualization, customizable and extensible",
    },
    "dplyr": {
        "name": "dplyr",
        "purpose": "Data manipulation with a consistent grammar of verbs",
        "install": 'install.packages("dplyr") # or via tidyverse',
        "key_functions": [
            "filter() — subset rows",
            "select() — subset columns",
            "mutate() — create/modify columns",
            "summarise() + group_by() — aggregate data",
            "arrange() — sort rows",
            "left_join(), inner_join() — merge data frames",
            "across() — apply functions across multiple columns",
        ],
        "use_case": "Data wrangling, cleaning, transformation",
    },
    "lme4": {
        "name": "lme4",
        "purpose": "Fit linear and generalized linear mixed-effects models",
        "install": 'install.packages("lme4")',
        "key_functions": [
            "lmer() — linear mixed model",
            "glmer() — generalized linear mixed model",
            "ranef() — extract random effects",
            "fixef() — extract fixed effects",
            "VarCorr() — variance components",
        ],
        "use_case": "Repeated measures, nested/hierarchical data, longitudinal studies",
    },
    "lmerTest": {
        "name": "lmerTest",
        "purpose": "Adds p-values to lme4 models via Satterthwaite/Kenward-Roger approximation",
        "install": 'install.packages("lmerTest")',
        "key_functions": [
            "Overloads lmer() to include p-values in summary()",
            "anova() with ddf options",
        ],
        "use_case": "Always load alongside lme4 when you need p-values for mixed models",
    },
    "car": {
        "name": "car",
        "purpose": "Companion to Applied Regression — diagnostics and Type II/III ANOVA",
        "install": 'install.packages("car")',
        "key_functions": [
            "Anova() — Type II/III sum of squares",
            "vif() — variance inflation factors",
            "leveneTest() — test homogeneity of variance",
            "qqPlot() — QQ plot with confidence envelope",
        ],
        "use_case": "Regression diagnostics, ANOVA with unbalanced designs",
    },
    "emmeans": {
        "name": "emmeans",
        "purpose": "Estimated marginal means (least-squares means) and pairwise comparisons",
        "install": 'install.packages("emmeans")',
        "key_functions": [
            "emmeans() — compute marginal means",
            "pairs() — pairwise comparisons",
            "contrast() — custom contrasts",
            "emmip() — interaction plot",
        ],
        "use_case": "Post-hoc comparisons for ANOVA, mixed models, any model with factors",
    },
    "performance": {
        "name": "performance",
        "purpose": "Model quality assessment — R², assumptions checks, model comparison",
        "install": 'install.packages("performance")',
        "key_functions": [
            "check_model() — comprehensive visual diagnostics",
            "r2() — R² for various model types",
            "check_normality(), check_heteroscedasticity()",
            "compare_performance() — compare models with AIC/BIC",
            "icc() — intraclass correlation coefficient",
        ],
        "use_case": "Checking model assumptions, comparing model fit",
    },
    "effectsize": {
        "name": "effectsize",
        "purpose": "Compute and interpret effect sizes for various statistical tests",
        "install": 'install.packages("effectsize")',
        "key_functions": [
            "cohens_d(), hedges_g() — mean comparisons",
            "eta_squared(), omega_squared() — ANOVA",
            "cramers_v(), phi() — categorical tests",
            "interpret_*() — interpret effect sizes",
        ],
        "use_case": "Reporting effect sizes alongside p-values",
    },
    "survival": {
        "name": "survival",
        "purpose": "Core survival analysis — Kaplan-Meier, Cox regression, parametric models",
        "install": 'install.packages("survival")',
        "key_functions": [
            "Surv() — create survival object",
            "survfit() — Kaplan-Meier estimator",
            "coxph() — Cox proportional hazards model",
            "survdiff() — log-rank test",
        ],
        "use_case": "Time-to-event analysis, clinical trials, reliability",
    },
    "survminer": {
        "name": "survminer",
        "purpose": "Publication-ready survival curve plots using ggplot2",
        "install": 'install.packages("survminer")',
        "key_functions": [
            "ggsurvplot() — Kaplan-Meier curves with risk tables",
            "ggforest() — forest plot for Cox model",
            "surv_median() — extract median survival",
        ],
        "use_case": "Visualizing survival analysis results",
    },
    "broom": {
        "name": "broom",
        "purpose": "Convert model outputs to tidy tibbles",
        "install": 'install.packages("broom")',
        "key_functions": [
            "tidy() — coefficients as tibble (estimate, std.error, p.value)",
            "glance() — model-level stats (R², AIC, BIC)",
            "augment() — observation-level data (fitted, residuals)",
        ],
        "use_case": "Programmatic access to model results, combining across models",
    },
    "psych": {
        "name": "psych",
        "purpose": "Psychometrics, factor analysis, reliability analysis, descriptive statistics",
        "install": 'install.packages("psych")',
        "key_functions": [
            "describe() — rich descriptive statistics",
            "alpha() — Cronbach's alpha reliability",
            "fa() — exploratory factor analysis",
            "fa.parallel() — parallel analysis for n factors",
            "corr.test() — correlation matrix with p-values",
            "KMO() — Kaiser-Meyer-Olkin measure",
        ],
        "use_case": "Scale reliability, factor analysis, survey development, descriptive stats",
    },
    "rstatix": {
        "name": "rstatix",
        "purpose": "Pipe-friendly framework for basic statistical tests with tidy output",
        "install": 'install.packages("rstatix")',
        "key_functions": [
            "t_test(), wilcox_test(), anova_test()",
            "shapiro_test(), levene_test()",
            "cohens_d(), eta_squared()",
            "get_summary_stats()",
            "identify_outliers()",
        ],
        "use_case": "Quick pipe-friendly stats, especially with ggpubr for annotated plots",
    },
    "pwr": {
        "name": "pwr",
        "purpose": "Power analysis for common statistical tests",
        "install": 'install.packages("pwr")',
        "key_functions": [
            "pwr.t.test() — t-tests",
            "pwr.anova.test() — one-way ANOVA",
            "pwr.r.test() — correlation",
            "pwr.chisq.test() — chi-square",
            "pwr.f2.test() — regression",
        ],
        "use_case": "Sample size planning, power calculations for grant proposals",
    },
    "report": {
        "name": "report",
        "purpose": "Auto-generate APA-style text reports from statistical models",
        "install": 'install.packages("report")',
        "key_functions": [
            "report() — generate full text report of a model or test",
            "report_table() — formatted results table",
        ],
        "use_case": "Writing results sections, APA reporting",
    },
    "brms": {
        "name": "brms",
        "purpose": "Bayesian regression models using Stan — extremely flexible and powerful",
        "install": 'install.packages("brms")',
        "key_functions": [
            "brm() — fit Bayesian model (same formula syntax as lm/lmer)",
            "prior() — set priors",
            "pp_check() — posterior predictive checks",
            "hypothesis() — Bayesian hypothesis testing",
        ],
        "use_case": "Bayesian analysis, complex models, when frequentist assumptions are problematic",
    },
    "gt": {
        "name": "gt",
        "purpose": "Create publication-quality tables",
        "install": 'install.packages("gt")',
        "key_functions": [
            "gt() — create table",
            "tab_header(), tab_spanner() — structure",
            "fmt_number(), fmt_percent() — formatting",
            "gtsave() — export to HTML/PDF/Word",
        ],
        "use_case": "Results tables, summary tables, any formatted table for reports",
    },
    "gtsummary": {
        "name": "gtsummary",
        "purpose": "Publication-ready summary and regression tables (Table 1)",
        "install": 'install.packages("gtsummary")',
        "key_functions": [
            "tbl_summary() — descriptive 'Table 1'",
            "tbl_regression() — regression results table",
            "tbl_merge() — combine tables side by side",
            "add_p() — add p-values to summary table",
        ],
        "use_case": "Clinical Table 1, regression tables for manuscripts",
    },

    # ── Additional packages (referenced in tests/tools but previously undocumented) ──
    "MASS": {
        "name": "MASS",
        "purpose": "Functions and datasets from Venables & Ripley — negative binomial GLMs, robust regression, ordinal regression, LDA",
        "install": 'install.packages("MASS")  # usually pre-installed with R',
        "key_functions": [
            "glm.nb() — negative binomial regression",
            "polr() — proportional odds logistic regression (ordinal)",
            "rlm() — robust linear regression (M-estimation)",
            "lda(), qda() — linear/quadratic discriminant analysis",
            "stepAIC() — stepwise model selection by AIC",
        ],
        "use_case": "Overdispersed count data, ordinal outcomes, robust regression, discriminant analysis",
    },
    "DHARMa": {
        "name": "DHARMa",
        "purpose": "Residual diagnostics for hierarchical (multi-level/mixed) regression models via simulation",
        "install": 'install.packages("DHARMa")',
        "key_functions": [
            "simulateResiduals() — create scaled residuals via simulation",
            "plot() — diagnostic plot suite (QQ, residuals vs predicted)",
            "testDispersion() — test over/underdispersion",
            "testZeroInflation() — test for excess zeros",
            "testOutliers() — test for outliers",
        ],
        "use_case": "Diagnosing GLMMs, Poisson/negative binomial models, zero-inflated models",
    },
    "MuMIn": {
        "name": "MuMIn",
        "purpose": "Multi-model inference — model selection, averaging, and R² for mixed models",
        "install": 'install.packages("MuMIn")',
        "key_functions": [
            "r.squaredGLMM() — marginal and conditional R² for mixed models",
            "dredge() — automated model selection across all subsets",
            "model.avg() — model averaging across candidate models",
            "AICc() — corrected AIC for small samples",
        ],
        "use_case": "Comparing mixed models, reporting R² for lmer/glmer, multi-model inference",
    },
    "lmtest": {
        "name": "lmtest",
        "purpose": "Diagnostic tests for linear regression models",
        "install": 'install.packages("lmtest")',
        "key_functions": [
            "bptest() — Breusch-Pagan test for heteroscedasticity",
            "dwtest() — Durbin-Watson test for autocorrelation",
            "lrtest() — likelihood ratio test comparing nested models",
            "coeftest() — coefficient tests with robust standard errors",
            "waldtest() — Wald test for model comparison",
        ],
        "use_case": "Checking regression assumptions, comparing nested models, robust inference",
    },
    "lavaan": {
        "name": "lavaan",
        "purpose": "Structural Equation Modeling (SEM) — path analysis, CFA, latent growth models",
        "install": 'install.packages("lavaan")',
        "key_functions": [
            "sem() — fit structural equation model",
            "cfa() — confirmatory factor analysis",
            "growth() — latent growth curve model",
            "fitMeasures() — CFI, TLI, RMSEA, SRMR",
            "parameterEstimates() — standardized/unstandardized estimates",
        ],
        "use_case": "Confirmatory factor analysis, mediation via SEM, latent variable modeling",
    },
    "pROC": {
        "name": "pROC",
        "purpose": "ROC curve analysis — AUC, confidence intervals, curve comparison",
        "install": 'install.packages("pROC")',
        "key_functions": [
            "roc() — compute ROC curve",
            "auc() — area under the curve",
            "ci.auc() — confidence interval for AUC",
            "plot.roc() — publication-ready ROC plot",
            "coords() — optimal threshold (Youden, closest.topleft)",
            "roc.test() — compare two ROC curves (DeLong test)",
        ],
        "use_case": "Evaluating binary classifiers, comparing diagnostic tests, finding optimal cutoffs",
    },
    "coin": {
        "name": "coin",
        "purpose": "Conditional inference — exact and approximate permutation tests",
        "install": 'install.packages("coin")',
        "key_functions": [
            "independence_test() — general independence test",
            "wilcox_test() — exact Wilcoxon rank-sum/signed-rank",
            "kruskal_test() — exact Kruskal-Wallis",
            "spearman_test() — permutation-based Spearman test",
            "maxstat_test() — maximally selected statistics",
        ],
        "use_case": "Exact nonparametric tests, small samples, permutation-based inference",
    },
    "corrplot": {
        "name": "corrplot",
        "purpose": "Visualization of correlation matrices with multiple display methods",
        "install": 'install.packages("corrplot")',
        "key_functions": [
            "corrplot() — plot correlation matrix (circle, square, ellipse, number, pie, shade methods)",
            "corrplot.mixed() — mixed display (upper/lower triangle different)",
            "cor.mtest() — significance tests for correlation matrix",
        ],
        "use_case": "Exploring variable relationships, multicollinearity diagnosis, publication correlation plots",
    },
    "factoextra": {
        "name": "factoextra",
        "purpose": "Extract and visualize results of PCA, clustering, and correspondence analysis",
        "install": 'install.packages("factoextra")',
        "key_functions": [
            "fviz_screeplot() — scree plot for PCA eigenvalues",
            "fviz_pca_biplot() — biplot of individuals and variables",
            "fviz_pca_var() — variable correlation circle",
            "fviz_cluster() — cluster visualization",
            "get_eigenvalue() — extract eigenvalues and variance explained",
        ],
        "use_case": "PCA visualization, cluster analysis plots, dimensionality reduction reporting",
    },
    "Hmisc": {
        "name": "Hmisc",
        "purpose": "Harrell miscellaneous — correlation matrices with p-values, data description, imputation",
        "install": 'install.packages("Hmisc")',
        "key_functions": [
            "rcorr() — correlation matrix with p-values (Pearson/Spearman)",
            "describe() — comprehensive data summary",
            "aregImpute() — multiple imputation using additive regression",
            "label() — variable labeling for analysis",
        ],
        "use_case": "Correlation matrices with significance, data exploration, variable labeling",
    },
    "simr": {
        "name": "simr",
        "purpose": "Power analysis for generalized linear mixed models via simulation",
        "install": 'install.packages("simr")',
        "key_functions": [
            "powerSim() — estimate power for a fitted mixed model",
            "powerCurve() — power across a range of sample sizes",
            "extend() — increase sample size of a fitted model for power calculation",
            "fixef() <- value — set expected effect size for simulation",
        ],
        "use_case": "Sample size planning for mixed models, longitudinal studies, nested designs",
    },
    "GGally": {
        "name": "GGally",
        "purpose": "Extension of ggplot2 — pairwise plots, correlation plots, model diagnostics",
        "install": 'install.packages("GGally")',
        "key_functions": [
            "ggpairs() — scatterplot matrix with correlations and distributions",
            "ggcorr() — correlation matrix heatmap",
            "ggcoef_model() — coefficient plot for regression models",
            "ggnostic() — regression diagnostic plots",
        ],
        "use_case": "Exploratory data analysis, pairwise variable relationships, model coefficient visualization",
    },
    "ordinal": {
        "name": "ordinal",
        "purpose": "Cumulative link models for ordinal (ordered) outcomes",
        "install": 'install.packages("ordinal")',
        "key_functions": [
            "clm() — cumulative link model (ordinal regression)",
            "clmm() — cumulative link mixed model (ordinal with random effects)",
            "nominal_test() — test proportional odds assumption",
            "scale_test() — test scale effects",
        ],
        "use_case": "Likert scale outcomes, ordered categorical data, ordinal mixed models",
    },
    "vcd": {
        "name": "vcd",
        "purpose": "Visualizing Categorical Data — mosaic plots, association plots, agreement charts",
        "install": 'install.packages("vcd")',
        "key_functions": [
            "mosaic() — mosaic plot for contingency tables",
            "assoc() — association plot (deviations from independence)",
            "fourfold() — fourfold display for 2x2 tables",
            "Kappa() — Cohen's/weighted Kappa for inter-rater agreement",
        ],
        "use_case": "Visualizing chi-square results, categorical data exploration, inter-rater reliability",
    },
    "FSA": {
        "name": "FSA",
        "purpose": "Fisheries Stock Analysis — also widely used for Dunn's post-hoc test",
        "install": 'install.packages("FSA")',
        "key_functions": [
            "dunnTest() — Dunn's test for pairwise comparisons after Kruskal-Wallis",
            "Summarize() — grouped summary statistics",
            "headtail() — view first and last rows",
        ],
        "use_case": "Post-hoc pairwise comparisons for Kruskal-Wallis, nonparametric multiple comparisons",
    },
}

SAMPLE_SIZE_GUIDELINES = {
    "t_test": "n = (Z_α/2 + Z_β)² × 2σ² / d² — rule of thumb: ~64 per group for medium effect (d=0.5) at 80% power",
    "anova": "Increases with number of groups. Use pwr.anova.test(). ~52 per group for medium effect (f=0.25), 3 groups",
    "correlation": "n ≈ (Z_α/2 + Z_β / r)² + 3 — ~85 for medium (r=0.3) at 80% power",
    "chi_square": "Depends on df and effect size. Use pwr.chisq.test(). Often 100+ per group",
    "regression": "Minimum: 10-20 observations per predictor. Green (1991): n ≥ 50 + 8k for R², n ≥ 104 + k for individual predictors",
    "mixed_model": "Complex — depends on ICC, number of clusters, cluster size. Use simr package for simulation-based power",
    "survival": "Depends on event rate, hazard ratio, accrual time. Use powerSurvEpi package",
}


# ═══════════════════════════════════════════════
# TOOLS
# ═══════════════════════════════════════════════

@mcp.tool()
def select_statistical_test(
    outcome_type: str,
    predictor_type: str,
    n_groups: int = 2,
    paired: bool = False,
    normal_data: bool = True,
    sample_size_per_group: int = 30,
) -> str:
    """Recommend the most appropriate statistical test based on study characteristics.

    Args:
        outcome_type: Type of dependent variable — 'continuous', 'binary', 'ordinal', 'count', 'time_to_event', 'categorical'
        predictor_type: Type of independent variable — 'categorical', 'continuous', 'mixed', 'none'
        n_groups: Number of groups being compared (default 2)
        paired: Whether observations are paired/repeated measures (default False)
        normal_data: Whether data is approximately normally distributed (default True)
        sample_size_per_group: Approximate sample size per group (default 30)
    """
    recommendations = []
    notes = []

    if sample_size_per_group < 30:
        notes.append("⚠️ Small sample size — consider nonparametric alternatives and exact tests.")

    if outcome_type == "continuous" and predictor_type == "categorical":
        if n_groups == 2:
            if paired:
                if normal_data:
                    rec = STATISTICAL_TESTS["paired_t_test"]
                else:
                    rec = STATISTICAL_TESTS["wilcoxon_signed_rank"]
            else:
                if normal_data:
                    rec = STATISTICAL_TESTS["welchs_t_test"]
                    notes.append("Welch's t-test is recommended as default (doesn't assume equal variances).")
                else:
                    rec = STATISTICAL_TESTS["mann_whitney"]
            recommendations.append(rec)
        elif n_groups >= 3:
            if paired:
                if normal_data:
                    rec = STATISTICAL_TESTS["repeated_measures_anova"]
                else:
                    rec = STATISTICAL_TESTS["friedman_test"]
            else:
                if normal_data:
                    rec = STATISTICAL_TESTS["one_way_anova"]
                    notes.append("If Levene's test is significant (unequal variances), use Welch's ANOVA instead.")
                else:
                    rec = STATISTICAL_TESTS["kruskal_wallis"]
            recommendations.append(rec)

    elif outcome_type == "continuous" and predictor_type == "continuous":
        recommendations.append(STATISTICAL_TESTS["pearson_correlation"])
        recommendations.append(STATISTICAL_TESTS["linear_regression"])
        if not normal_data:
            notes.append("Consider Spearman correlation if linearity/normality assumptions are violated.")

    elif outcome_type == "continuous" and predictor_type == "mixed":
        recommendations.append(STATISTICAL_TESTS["ancova"])
        recommendations.append(STATISTICAL_TESTS["multiple_regression"])
        notes.append("Use ANCOVA if primary interest is group differences with covariate control; multiple regression for general prediction.")

    elif outcome_type == "binary":
        recommendations.append(STATISTICAL_TESTS["logistic_regression"])
        if predictor_type == "categorical" and n_groups == 2:
            recommendations.append(STATISTICAL_TESTS["chi_square_independence"])

    elif outcome_type == "ordinal":
        recommendations.append(STATISTICAL_TESTS["ordinal_regression"])
        if predictor_type == "categorical" and n_groups == 2 and not paired:
            recommendations.append(STATISTICAL_TESTS["mann_whitney"])

    elif outcome_type == "count":
        recommendations.append(STATISTICAL_TESTS["poisson_regression"])
        recommendations.append(STATISTICAL_TESTS["negative_binomial_regression"])
        notes.append("Start with Poisson; if overdispersed (variance > mean), use negative binomial.")

    elif outcome_type == "time_to_event":
        recommendations.append(STATISTICAL_TESTS["kaplan_meier"])
        recommendations.append(STATISTICAL_TESTS["cox_regression"])

    elif outcome_type == "categorical" and predictor_type == "categorical":
        if sample_size_per_group < 5:
            recommendations.append(STATISTICAL_TESTS["fishers_exact_test"])
            notes.append("Fisher's exact test preferred when expected cell counts < 5.")
        else:
            recommendations.append(STATISTICAL_TESTS["chi_square_independence"])
            if sample_size_per_group < 20:
                notes.append("Also consider Fisher's exact test if any expected cell counts < 5.")

    if not recommendations:
        return (
            "I couldn't determine a clear recommendation with those parameters. "
            "Try providing more detail about your study design, or use the "
            "get_test_details tool to look up specific tests."
        )

    result = "# Recommended Statistical Test(s)\n\n"
    for i, rec in enumerate(recommendations, 1):
        result += f"## Option {i}: {rec['name']}\n"
        result += f"**Purpose:** {rec['purpose']}\n"
        result += f"**R Code:** `{rec['r_function']}`\n"
        result += f"**Packages:** {', '.join(rec['r_packages'])}\n"
        result += f"**Effect Size:** {rec['effect_size']}\n"
        result += f"**Assumptions:**\n"
        for a in rec["assumptions"]:
            result += f"  - {a}\n"
        result += f"**Nonparametric Alternative:** {rec['nonparametric_alt']}\n\n"
        result += f"**Example Code:**\n```r\n{rec['example']}\n```\n\n"

    if notes:
        result += "## Notes\n"
        for note in notes:
            result += f"- {note}\n"

    return result


@mcp.tool()
def get_test_details(test_name: str) -> str:
    """Get comprehensive details about a specific statistical test.

    Args:
        test_name: Name or key of the test (e.g., 'linear_regression', 'chi_square', 'paired_t_test', 'cox_regression'). Use list_all_tests to see available tests.
    """
    # Fuzzy match
    test_name_lower = test_name.lower().replace(" ", "_").replace("-", "_").replace("'", "")
    
    # Direct match
    if test_name_lower in STATISTICAL_TESTS:
        test = STATISTICAL_TESTS[test_name_lower]
    else:
        # Search by name
        matches = []
        for key, val in STATISTICAL_TESTS.items():
            if test_name_lower in key or test_name_lower in val["name"].lower():
                matches.append((key, val))
        if len(matches) == 1:
            key, test = matches[0]
        elif len(matches) > 1:
            return "Multiple matches found:\n" + "\n".join(
                f"  - {k}: {v['name']}" for k, v in matches
            )
        else:
            return f"Test '{test_name}' not found. Use list_all_tests() to see available tests."

    result = f"# {test['name']}\n\n"
    result += f"**Category:** {test['category']}\n"
    result += f"**Purpose:** {test['purpose']}\n"
    result += f"**When to Use:** {test['when_to_use']}\n\n"
    result += f"## Assumptions\n"
    for a in test["assumptions"]:
        result += f"- {a}\n"
    result += f"\n## R Implementation\n"
    result += f"**Function:** `{test['r_function']}`\n"
    result += f"**Packages:** {', '.join(test['r_packages'])}\n\n"
    result += f"## Effect Size\n{test['effect_size']}\n\n"
    result += f"## Nonparametric Alternative\n{test['nonparametric_alt']}\n\n"
    result += f"## Example R Code\n```r\n{test['example']}\n```\n"
    return result


@mcp.tool()
def list_all_tests(category: str = "all") -> str:
    """List all available statistical tests, optionally filtered by category.

    Args:
        category: Filter by category — 'all', 'comparing_means', 'correlation', 'categorical', 'regression', 'nonparametric', 'mixed_models', 'survival', 'multivariate'
    """
    result = "# Available Statistical Tests\n\n"
    categories = {}
    for key, test in STATISTICAL_TESTS.items():
        cat = test["category"]
        if category != "all" and cat != category:
            continue
        if cat not in categories:
            categories[cat] = []
        categories[cat].append((key, test["name"], test["purpose"]))

    for cat, tests in categories.items():
        result += f"## {cat.replace('_', ' ').title()}\n"
        for key, name, purpose in tests:
            result += f"- **{name}** (`{key}`): {purpose}\n"
        result += "\n"

    return result


@mcp.tool()
def get_r_package_info(package_name: str) -> str:
    """Get detailed information about an R package including key functions and use cases.

    Args:
        package_name: Name of the R package (e.g., 'ggplot2', 'lme4', 'dplyr')
    """
    name_lower = package_name.lower()
    if name_lower in R_PACKAGES_DB:
        pkg = R_PACKAGES_DB[name_lower]
    else:
        matches = [
            (k, v) for k, v in R_PACKAGES_DB.items()
            if name_lower in k or name_lower in v["purpose"].lower()
        ]
        if len(matches) == 1:
            _, pkg = matches[0]
        elif matches:
            return "Multiple matches:\n" + "\n".join(
                f"  - {k}: {v['purpose']}" for k, v in matches
            )
        else:
            return f"Package '{package_name}' not in the knowledge base. It may still exist on CRAN — check https://cran.r-project.org/package={package_name}"

    result = f"# {pkg['name']}\n\n"
    result += f"**Purpose:** {pkg['purpose']}\n"
    result += f"**Install:** `{pkg['install']}`\n"
    result += f"**Use Case:** {pkg['use_case']}\n\n"
    result += "## Key Functions\n"
    for func in pkg["key_functions"]:
        result += f"- `{func}`\n"
    return result


@mcp.tool()
def recommend_r_packages(task: str) -> str:
    """Recommend R packages for a specific research task.

    Args:
        task: Describe what you need to do (e.g., 'survival analysis', 'mixed models', 'create publication tables', 'factor analysis', 'power analysis')
    """
    task_lower = task.lower()

    # Task-to-package mapping
    task_map = {
        "data wrangling": ["tidyverse", "dplyr"],
        "data cleaning": ["tidyverse", "dplyr"],
        "visualization": ["ggplot2"],
        "plot": ["ggplot2"],
        "mixed model": ["lme4", "lmerTest", "emmeans", "performance"],
        "repeated measures": ["lme4", "lmerTest", "emmeans"],
        "hierarchical": ["lme4", "lmerTest"],
        "multilevel": ["lme4", "lmerTest"],
        "anova": ["car", "emmeans", "effectsize", "rstatix"],
        "regression": ["car", "performance", "broom", "effectsize"],
        "logistic": ["broom", "pROC"],
        "survival": ["survival", "survminer"],
        "time to event": ["survival", "survminer"],
        "factor analysis": ["psych"],
        "reliability": ["psych"],
        "cronbach": ["psych"],
        "scale development": ["psych"],
        "pca": ["psych"],
        "dimensionality": ["psych"],
        "power": ["pwr"],
        "sample size": ["pwr"],
        "bayesian": ["brms"],
        "table": ["gt", "gtsummary"],
        "publication": ["gt", "gtsummary", "report"],
        "apa": ["report", "gtsummary"],
        "results": ["report", "broom"],
        "effect size": ["effectsize"],
        "descriptive": ["psych", "rstatix"],
        "assumption": ["performance", "car"],
        "diagnostic": ["performance", "car"],
        "post-hoc": ["emmeans"],
        "pairwise": ["emmeans", "rstatix"],
        "categorical": ["rstatix"],
        "chi-square": ["rstatix"],
        "nonparametric": ["rstatix"],
        "count": ["MASS", "AER"],
        "poisson": ["MASS", "AER"],
        "missing data": ["mice", "naniar"],
        "imputation": ["mice", "naniar", "Hmisc"],
        "mediation": ["mediation", "lavaan"],
        "moderation": ["interactions"],
        "sem": ["lavaan"],
        "structural equation": ["lavaan"],
        "roc": ["pROC"],
        "permutation": ["coin"],
        "exact test": ["coin"],
        "ordinal model": ["ordinal", "MASS"],
        "ordinal": ["ordinal", "MASS"],
        "clustering": ["factoextra"],
        "correlation plot": ["corrplot", "GGally"],
        "pairwise plot": ["GGally"],
        "multiple comparisons": ["emmeans", "rstatix"],
        "residual diagnostics": ["DHARMa", "performance"],
        "glmm diagnostic": ["DHARMa"],
        "model selection": ["MuMIn"],
        "mosaic plot": ["vcd"],
        "dunn": ["FSA"],
    }

    matched_packages = set()
    for keyword, packages in task_map.items():
        if keyword in task_lower:
            matched_packages.update(packages)

    if not matched_packages:
        return (
            f"No specific matches for '{task}'. Here are generally useful packages:\n"
            "- tidyverse (data wrangling + ggplot2)\n"
            "- rstatix (pipe-friendly stats)\n"
            "- performance (model diagnostics)\n"
            "- broom (tidy model output)\n"
            "- report (APA-style results)\n"
            "\nTry rephrasing your task or use list_r_packages() to browse all."
        )

    result = f"# Recommended Packages for: {task}\n\n"
    for pkg_name in sorted(matched_packages):
        if pkg_name in R_PACKAGES_DB:
            pkg = R_PACKAGES_DB[pkg_name]
            result += f"## {pkg['name']}\n"
            result += f"{pkg['purpose']}\n"
            result += f"Install: `{pkg['install']}`\n\n"
        else:
            result += f"## {pkg_name}\n"
            result += f"Install: `install.packages(\"{pkg_name}\")`\n\n"

    return result


@mcp.tool()
def list_r_packages() -> str:
    """List all R packages in the knowledge base with their purposes."""
    result = "# R Packages Reference\n\n"
    for name, pkg in sorted(R_PACKAGES_DB.items()):
        result += f"- **{pkg['name']}**: {pkg['purpose']}\n"
    return result


@mcp.tool()
def check_assumptions(test_name: str) -> str:
    """Get a detailed guide on how to check assumptions for a statistical test, with R code.

    Args:
        test_name: The test to check assumptions for (e.g., 'linear_regression', 'one_way_anova', 't_test')
    """
    test_name_lower = test_name.lower().replace(" ", "_").replace("-", "_").replace("'", "")

    # Map common shortcuts
    shortcuts = {
        "t_test": "independent_t_test",
        "ttest": "independent_t_test",
        "welchs": "welchs_t_test",
        "wilcoxon": "wilcoxon_signed_rank",
        "anova": "one_way_anova",
        "regression": "linear_regression",
        "lm": "linear_regression",
        "logistic": "logistic_regression",
        "glm": "logistic_regression",
        "mixed": "linear_mixed_model",
        "lmer": "linear_mixed_model",
        "cox": "cox_regression",
        "fisher": "fishers_exact_test",
        "fishers": "fishers_exact_test",
        "fishers_exact": "fishers_exact_test",
        "ancova": "ancova",
        "manova": "manova",
        "welch_anova": "welchs_anova",
        "welchs": "welchs_anova",
        "negative_binomial": "negative_binomial_regression",
        "neg_binomial": "negative_binomial_regression",
        "negbin": "negative_binomial_regression",
    }
    test_key = shortcuts.get(test_name_lower, test_name_lower)

    if test_key not in STATISTICAL_TESTS:
        # Fuzzy search
        for key in STATISTICAL_TESTS:
            if test_name_lower in key:
                test_key = key
                break

    if test_key not in STATISTICAL_TESTS:
        return f"Test '{test_name}' not found. Use list_all_tests() to see options."

    test = STATISTICAL_TESTS[test_key]
    result = f"# Assumption Checks for {test['name']}\n\n"

    assumption_checks = {
        "Independence of observations": {
            "how": "Design-based — ensure observations come from independent subjects/units.",
            "r_code": "# Check with Durbin-Watson test (for regression residuals):\ncar::durbinWatsonTest(model)",
        },
        "Normal distribution in each group (or n > 30 per group)": {
            "how": "Visual (QQ plot, histogram) + Shapiro-Wilk test per group. With n > 30, CLT applies.",
            "r_code": "# Visual:\nggplot(df, aes(sample = score)) + stat_qq() + stat_qq_line() + facet_wrap(~group)\n\n# Shapiro-Wilk per group:\ndf |> group_by(group) |> rstatix::shapiro_test(score)",
        },
        "Normality of residuals": {
            "how": "QQ plot of residuals + Shapiro-Wilk test on residuals.",
            "r_code": "# Visual diagnostics:\nperformance::check_model(model)\n\n# Formal test:\nshapiro.test(residuals(model))\n\n# QQ plot:\ncar::qqPlot(residuals(model))",
        },
        "Homogeneity of variances (Levene's test)": {
            "how": "Levene's test (p > 0.05 = assumption met). Also visual: boxplots of spread.",
            "r_code": 'car::leveneTest(score ~ group, data = df)\n\n# Visual:\nggplot(df, aes(x = group, y = score)) + geom_boxplot()',
        },
        "Homogeneity of variances": {
            "how": "Levene's test (p > 0.05 = assumption met).",
            "r_code": "car::leveneTest(score ~ group, data = df)",
        },
        "Homoscedasticity (constant variance of residuals)": {
            "how": "Residuals vs fitted plot — should show no funnel shape. Breusch-Pagan test.",
            "r_code": "# Visual:\nplot(model, which = 1)\n\n# Formal test:\nlmtest::bptest(model)\n\n# Or:\nperformance::check_heteroscedasticity(model)",
        },
        "Homoscedasticity": {
            "how": "Residuals vs fitted plot — no funnel shape.",
            "r_code": "plot(model, which = 1)\nperformance::check_heteroscedasticity(model)",
        },
        "Linearity": {
            "how": "Residuals vs fitted plot — should show no systematic pattern. Component+Residual plots.",
            "r_code": "# Residuals vs fitted:\nplot(model, which = 1)\n\n# Component+Residual plots:\ncar::crPlots(model)\n\n# Comprehensive:\nperformance::check_model(model)",
        },
        "No multicollinearity (for multiple regression)": {
            "how": "VIF < 5 (conservative) or < 10 (lenient). Correlation matrix of predictors.",
            "r_code": "# VIF:\ncar::vif(model)\n\n# Correlation matrix:\ncor(df[, predictors])\ncorrplot::corrplot(cor(df[, predictors]))",
        },
        "No multicollinearity": {
            "how": "VIF < 5 (conservative) or < 10.",
            "r_code": "car::vif(model)",
        },
        "Sphericity (Mauchly's test)": {
            "how": "Mauchly's test (in ANOVA output). If violated, apply Greenhouse-Geisser or Huynh-Feldt correction.",
            "r_code": '# Using afex (handles automatically):\nlibrary(afex)\nmodel <- aov_ez("id", "score", df, within = "condition")\nsummary(model)  # GG correction applied by default',
        },
        "Proportional hazards (Schoenfeld test)": {
            "how": "Schoenfeld residuals test. p > 0.05 for each covariate = assumption met.",
            "r_code": "cox.zph(model)\nplot(cox.zph(model))  # visual check",
        },
        "Proportional odds assumption": {
            "how": "Brant test. p > 0.05 for each predictor = assumption met.",
            "r_code": "brant::brant(model)",
        },
        "Differences are normally distributed": {
            "how": "Compute differences, then QQ plot + Shapiro-Wilk.",
            "r_code": "diffs <- df$post - df$pre\nshapiro.test(diffs)\nqqnorm(diffs); qqline(diffs)",
        },
        "Linearity of log-odds (logit) and continuous predictors": {
            "how": "Box-Tidwell test — interaction between predictor and its log should be non-significant.",
            "r_code": "# Box-Tidwell test:\ncar::boxTidwell(outcome ~ continuous_pred, data = df)",
        },
        "Mean equals variance (equidispersion)": {
            "how": "Dispersion test. Ratio of deviance/df should be ≈ 1.",
            "r_code": "AER::dispersiontest(model)\n# Or check: deviance(model) / df.residual(model)  # should be ≈ 1",
        },
        "No significant outliers": {
            "how": "Identify outliers using boxplot rule (1.5×IQR) or z-scores > 3. Cook's D for regression.",
            "r_code": "# Boxplot method:\nrstatix::identify_outliers(df, score)\n\n# Cook's distance (regression):\nplot(model, which = 4)\n# Observations with Cook's D > 4/n are influential",
        },
        "Bivariate normality": {
            "how": "Check marginal normality of each variable + scatterplot for elliptical shape. Mardia's test for formal check.",
            "r_code": "# Marginal normality:\nshapiro.test(df$x)\nshapiro.test(df$y)\n\n# Visual:\nggplot(df, aes(x, y)) + geom_point() + stat_ellipse()\n\n# Mardia's test:\npsych::mardia(df[, c('x', 'y')])",
        },
        "Linear relationship": {
            "how": "Scatterplot should show a linear pattern. Residuals vs fitted should show no curvature.",
            "r_code": "# Scatterplot:\nggplot(df, aes(x, y)) + geom_point() + geom_smooth(method = 'lm') + geom_smooth(method = 'loess', color = 'red')\n\n# If model exists:\nplot(model, which = 1)",
        },
        "Independence of residuals": {
            "how": "Durbin-Watson test (p > 0.05 = no autocorrelation). Also check study design.",
            "r_code": "car::durbinWatsonTest(model)",
        },
        "Symmetric distribution of differences": {
            "how": "Histogram of differences should be roughly symmetric (not skewed).",
            "r_code": "diffs <- df$post - df$pre\nhist(diffs, main = 'Distribution of Differences')\n# Or:\nggplot(data.frame(d = diffs), aes(x = d)) + geom_histogram(bins = 20) + geom_vline(xintercept = median(diffs))",
        },
        "Normality of random effects": {
            "how": "QQ plot of estimated random effects. Should follow a normal distribution.",
            "r_code": "# Extract random effects:\nre <- ranef(model)$subject$`(Intercept)`\nqqnorm(re); qqline(re)\n\n# Or use performance:\nperformance::check_model(model)",
        },
        "Non-informative censoring": {
            "how": "Design-based assumption — censoring should not be related to the outcome. Compare censored vs uncensored on baseline characteristics.",
            "r_code": "# Compare baseline characteristics:\ndf$censored <- 1 - df$event\nt.test(baseline_var ~ censored, data = df)  # should be non-significant",
        },
        "Homogeneity of regression slopes (no covariate × group interaction)": {
            "how": "Test the interaction between covariate and group factor — it should be non-significant.",
            "r_code": "# Fit model with interaction:\ninteraction_model <- lm(outcome ~ covariate * group, data = df)\nanova(interaction_model)\n# The covariate:group interaction should be non-significant (p > 0.05)",
        },
        "Linear relationship between covariate and outcome within each group": {
            "how": "Scatterplot of covariate vs outcome, colored by group — lines should be roughly parallel and linear.",
            "r_code": "ggplot(df, aes(x = covariate, y = outcome, color = group)) +\n  geom_point() +\n  geom_smooth(method = 'lm', se = FALSE)",
        },
        "Multivariate normality (each group)": {
            "how": "Mardia's test for multivariate skewness and kurtosis. Also Henze-Zirkler test.",
            "r_code": "# Mardia's test:\npsych::mardia(df[df$group == 'A', c('y1', 'y2', 'y3')])\n\n# Or using MVN package:\n# MVN::mvn(df[, dvs], mvnTest = 'hz')  # Henze-Zirkler test",
        },
        "Homogeneity of covariance matrices (Box's M test)": {
            "how": "Box's M test — p > 0.001 (use strict alpha because test is sensitive). Pillai's trace is most robust to violations.",
            "r_code": "# Box's M test:\nheplots::boxM(df[, c('y1', 'y2', 'y3')], df$group)\n\n# If violated, prefer Pillai's trace in summary(manova_model, test = 'Pillai')",
        },
        "Overdispersion present (variance > mean)": {
            "how": "Dispersion test on a Poisson model — significant result confirms overdispersion, justifying negative binomial.",
            "r_code": "# Fit Poisson first:\nmodel_pois <- glm(count ~ predictors, family = poisson, data = df)\n\n# Test overdispersion:\nAER::dispersiontest(model_pois)\n\n# Also check: mean(df$count) vs var(df$count)\nperformance::check_overdispersion(model_pois)",
        },
    }

    def _find_assumption_check(assumption_text, checks_dict):
        """Find the best matching assumption check using exact then substring match."""
        # Exact match first
        if assumption_text in checks_dict:
            return checks_dict[assumption_text]
        # Substring match: find check keys contained in the assumption or vice versa
        assumption_lower = assumption_text.lower()
        for key, val in checks_dict.items():
            key_lower = key.lower()
            # Check if the core concept matches (strip parenthetical qualifiers)
            key_core = key_lower.split("(")[0].strip()
            assumption_core = assumption_lower.split("(")[0].strip()
            if key_core and assumption_core and (key_core in assumption_lower or assumption_core in key_lower):
                return val
        return None

    for assumption in test["assumptions"]:
        result += f"## {assumption}\n"
        check = _find_assumption_check(assumption, assumption_checks)
        if check:
            result += f"**How to check:** {check['how']}\n\n"
            result += f"```r\n{check['r_code']}\n```\n\n"
        else:
            result += "Check the relevant literature for testing procedures.\n\n"

    result += "## Quick All-in-One Check\n"
    result += "```r\n# For regression-type models:\nperformance::check_model(model)  # comprehensive visual diagnostics\n```\n"

    return result


@mcp.tool()
def generate_analysis_script(
    design: str,
    outcome_var: str,
    predictor_vars: str,
    outcome_type: str = "continuous",
    data_file: str = "data.csv",
) -> str:
    """Generate a complete R analysis script for a research design.

    Args:
        design: Study design — 'between_groups', 'within_subjects', 'mixed_design', 'correlational', 'regression', 'survival', 'longitudinal'
        outcome_var: Name of the outcome/dependent variable
        predictor_vars: Comma-separated predictor/independent variable names
        outcome_type: Type of outcome — 'continuous', 'binary', 'ordinal', 'count' (default 'continuous')
        data_file: Path to data file (default 'data.csv')
    """
    predictors = [p.strip() for p in predictor_vars.split(",")]
    pred_str = " + ".join(predictors)

    script = f"""# ══════════════════════════════════════════════════════
# Research Analysis Script
# Design: {design}
# Outcome: {outcome_var} ({outcome_type})
# Predictors: {', '.join(predictors)}
# ══════════════════════════════════════════════════════

# ── 1. Load Packages ─────────────────────────────────
library(tidyverse)
library(performance)
library(effectsize)
library(report)
library(broom)

# ── 2. Import & Inspect Data ─────────────────────────
df <- read_csv("{data_file}")

# Quick overview
glimpse(df)
summary(df)

# Check for missing data
colSums(is.na(df))

# ── 3. Descriptive Statistics ────────────────────────
"""

    if design in ["between_groups", "within_subjects", "mixed_design"]:
        script += f"""df |>
  group_by({predictors[0]}) |>
  summarise(
    n = n(),
    mean = mean({outcome_var}, na.rm = TRUE),
    sd = sd({outcome_var}, na.rm = TRUE),
    median = median({outcome_var}, na.rm = TRUE),
    min = min({outcome_var}, na.rm = TRUE),
    max = max({outcome_var}, na.rm = TRUE)
  )
"""
    else:
        script += f"""psych::describe(df |> select({outcome_var}, {', '.join(predictors)}))\n"""

    script += f"""
# ── 4. Visualization ─────────────────────────────────
"""

    if design == "between_groups":
        script += f"""ggplot(df, aes(x = {predictors[0]}, y = {outcome_var}, fill = {predictors[0]})) +
  geom_boxplot(alpha = 0.7, outlier.shape = NA) +
  geom_jitter(width = 0.2, alpha = 0.3) +
  theme_minimal() +
  labs(title = "{outcome_var} by {predictors[0]}")
"""
    elif design == "correlational":
        script += f"""ggplot(df, aes(x = {predictors[0]}, y = {outcome_var})) +
  geom_point(alpha = 0.5) +
  geom_smooth(method = "lm", se = TRUE) +
  theme_minimal() +
  labs(title = "{outcome_var} vs {predictors[0]}")
"""
    elif design == "regression":
        script += f"""# Outcome distribution
ggplot(df, aes(x = {outcome_var})) +
  geom_histogram(bins = 30, fill = "steelblue", alpha = 0.7) +
  theme_minimal()

# Pairwise scatterplots
GGally::ggpairs(df |> select({outcome_var}, {', '.join(predictors)}))
"""
    else:
        script += f"""ggplot(df, aes(x = {predictors[0]}, y = {outcome_var})) +
  geom_point(alpha = 0.5) +
  theme_minimal()
"""

    script += f"""
# ── 5. Statistical Analysis ──────────────────────────
"""

    if design == "between_groups" and outcome_type == "continuous":
        if len(predictors) == 1:
            script += f"""# Check assumptions
car::leveneTest({outcome_var} ~ {predictors[0]}, data = df)
df |> group_by({predictors[0]}) |> rstatix::shapiro_test({outcome_var})

# Main analysis (Welch's t-test or ANOVA)
n_groups <- n_distinct(df${predictors[0]})

if (n_groups == 2) {{
  # t-test
  model <- t.test({outcome_var} ~ {predictors[0]}, data = df)
  print(model)
  effectsize::cohens_d({outcome_var} ~ {predictors[0]}, data = df)
}} else {{
  # One-way ANOVA
  model <- aov({outcome_var} ~ {predictors[0]}, data = df)
  summary(model)
  effectsize::eta_squared(model)
  TukeyHSD(model)  # post-hoc
}}
"""
        else:
            script += f"""# Factorial ANOVA
library(car)
model <- aov({outcome_var} ~ {' * '.join(predictors)}, data = df)
car::Anova(model, type = 3)
effectsize::eta_squared(model, partial = TRUE)

# Post-hoc
library(emmeans)
emmeans(model, pairwise ~ {predictors[0]} | {predictors[1]})
"""

    elif design == "regression":
        if outcome_type == "continuous":
            script += f"""model <- lm({outcome_var} ~ {pred_str}, data = df)
summary(model)
confint(model)

# Diagnostics
performance::check_model(model)
car::vif(model)  # multicollinearity

# Effect sizes
effectsize::standardize_parameters(model)
"""
        elif outcome_type == "binary":
            script += f"""model <- glm({outcome_var} ~ {pred_str}, data = df, family = binomial)
summary(model)
exp(coef(model))       # odds ratios
exp(confint(model))    # CI for odds ratios

# Model performance
performance::performance(model)
"""
        elif outcome_type == "count":
            script += f"""model <- glm({outcome_var} ~ {pred_str}, data = df, family = poisson)
summary(model)
AER::dispersiontest(model)

# If overdispersed, use negative binomial:
# model <- MASS::glm.nb({outcome_var} ~ {pred_str}, data = df)
"""

    elif design == "correlational":
        script += f"""# Pearson correlation
model <- cor.test(df${predictors[0]}, df${outcome_var})
print(model)

# Full correlation matrix
cor_matrix <- df |> select({outcome_var}, {', '.join(predictors)}) |> cor(use = "complete.obs")
corrplot::corrplot(cor_matrix, method = "number", type = "lower")

# Simple linear regression (for report/broom compatibility)
model <- lm({outcome_var} ~ {predictors[0]}, data = df)
summary(model)
"""

    elif design == "within_subjects":
        script += f"""library(afex)
model <- aov_ez("id", "{outcome_var}", df, within = "{predictors[0]}")
summary(model)

library(emmeans)
emmeans(model, pairwise ~ {predictors[0]})
"""

    elif design == "longitudinal" or design == "mixed_design":
        script += f"""library(lme4)
library(lmerTest)

model <- lmer({outcome_var} ~ {pred_str} + (1 | id), data = df)
summary(model)
MuMIn::r.squaredGLMM(model)

library(emmeans)
emmeans(model, pairwise ~ {predictors[0]})
"""

    elif design == "survival":
        script += f"""library(survival)
library(survminer)

surv_obj <- Surv(df$time, df$event)
fit <- survfit(surv_obj ~ {predictors[0]}, data = df)
ggsurvplot(fit, pval = TRUE, risk.table = TRUE)

# Cox regression
model <- coxph(surv_obj ~ {pred_str}, data = df)
summary(model)
cox.zph(model)  # proportional hazards check
"""

    script += f"""
# ── 6. Report Results ────────────────────────────────
report::report(model)

# Tidy output
broom::tidy(model, conf.int = TRUE)
broom::glance(model)
"""

    return script


@mcp.tool()
def power_analysis_guide(test_type: str, effect_size: str = "medium") -> str:
    """Get power analysis R code and sample size guidance for a given test.

    Args:
        test_type: Type of test — 't_test', 'anova', 'correlation', 'regression', 'chi_square', 'mixed_model', 'survival'
        effect_size: Expected effect size — 'small', 'medium', 'large', or a numeric value
    """
    effect_sizes = {
        "t_test": {"small": 0.2, "medium": 0.5, "large": 0.8},
        "anova": {"small": 0.1, "medium": 0.25, "large": 0.4},
        "correlation": {"small": 0.1, "medium": 0.3, "large": 0.5},
        "regression": {"small": 0.02, "medium": 0.15, "large": 0.35},
        "chi_square": {"small": 0.1, "medium": 0.3, "large": 0.5},
    }

    result = f"# Power Analysis: {test_type}\n\n"

    if test_type in SAMPLE_SIZE_GUIDELINES:
        result += f"**Rule of Thumb:** {SAMPLE_SIZE_GUIDELINES[test_type]}\n\n"

    es_val = effect_size
    if effect_size in ["small", "medium", "large"] and test_type in effect_sizes:
        es_val = effect_sizes[test_type][effect_size]
        result += f"**Effect Size ({effect_size}):** {es_val}\n\n"

    result += "## R Code\n```r\nlibrary(pwr)\n\n"

    if test_type == "t_test":
        result += f"""# Two-sample t-test power analysis
pwr.t.test(
  d = {es_val},           # Cohen's d effect size
  sig.level = 0.05,       # alpha
  power = 0.80,           # desired power
  type = "two.sample",    # independent groups
  alternative = "two.sided"
)

# Paired t-test
pwr.t.test(d = {es_val}, sig.level = 0.05, power = 0.80, type = "paired")
"""
    elif test_type == "anova":
        result += f"""# One-way ANOVA
pwr.anova.test(
  k = 3,                  # number of groups
  f = {es_val},           # Cohen's f effect size
  sig.level = 0.05,
  power = 0.80
)
"""
    elif test_type == "correlation":
        result += f"""# Correlation
pwr.r.test(
  r = {es_val},           # expected correlation
  sig.level = 0.05,
  power = 0.80,
  alternative = "two.sided"
)
"""
    elif test_type == "regression":
        result += f"""# Multiple regression (f² test)
pwr.f2.test(
  u = 3,                  # number of predictors
  f2 = {es_val},          # Cohen's f² effect size
  sig.level = 0.05,
  power = 0.80
)

# Note: total N = v + u + 1 (v = denominator df from output)
"""
    elif test_type == "chi_square":
        result += f"""# Chi-square test
pwr.chisq.test(
  w = {es_val},           # Cohen's w effect size
  df = 2,                 # degrees of freedom = (rows-1)*(cols-1)
  sig.level = 0.05,
  power = 0.80
)
"""
    elif test_type == "mixed_model":
        result += """# Mixed models require simulation-based power analysis
library(simr)

# 1. Fit your pilot model
# model <- lmer(y ~ treatment * time + (1 | subject), data = pilot_data)

# 2. Set the effect size you want to detect
# fixef(model)["treatment"] <- 0.5  # expected effect

# 3. Run power simulation
# power_result <- powerSim(model, test = fixed("treatment"), nsim = 100)
# print(power_result)

# 4. Explore sample sizes
# power_curve <- powerCurve(model, test = fixed("treatment"),
#                           along = "subject", breaks = seq(20, 100, 10))
# plot(power_curve)
"""
    elif test_type == "survival":
        result += """# Survival analysis power
library(powerSurvEpi)

# Log-rank test
ssizeCT.default(
  power = 0.80,
  k = 1,                  # ratio of n2/n1
  pE = 0.5,              # event probability in control
  pC = 0.35,             # event probability in treatment
  RR = 0.7,              # hazard ratio to detect
  alpha = 0.05
)
"""

    result += "```\n"
    return result


@mcp.tool()
def effect_size_calculator(test_type: str, values: str) -> str:
    """Provide the R code to calculate an effect size from test statistics or raw data.

    Args:
        test_type: Type of effect size — 'cohens_d', 'eta_squared', 'cramers_v', 'odds_ratio', 'r_squared', 'cohens_f'
        values: Description of what values you have (e.g., 'means: 5.2 vs 4.1, pooled_sd: 1.5' or 'from_model')
    """
    result = f"# Effect Size Calculation: {test_type}\n\n"

    if test_type == "cohens_d":
        result += """## Cohen's d (mean difference)
Interpretation: small = 0.2, medium = 0.5, large = 0.8

```r
library(effectsize)

# From raw data (two groups):
cohens_d(score ~ group, data = df)

# From t-test result:
result <- t.test(score ~ group, data = df)
effectsize::cohens_d(result)

# Manual calculation:
# d = (M1 - M2) / SD_pooled
```
"""
    elif test_type == "eta_squared":
        result += """## Eta-squared / Partial Eta-squared (ANOVA)
Interpretation: small = 0.01, medium = 0.06, large = 0.14

```r
library(effectsize)

model <- aov(score ~ group, data = df)

# Eta-squared
eta_squared(model)

# Partial eta-squared (better for factorial designs)
eta_squared(model, partial = TRUE)

# Omega-squared (less biased)
omega_squared(model)
```
"""
    elif test_type == "cramers_v":
        result += """## Cramér's V (categorical association)
Interpretation: small = 0.1, medium = 0.3, large = 0.5

```r
library(effectsize)

tbl <- table(df$var1, df$var2)
cramers_v(tbl)

# Or from chi-square result:
result <- chisq.test(tbl)
cramers_v(result)
```
"""
    elif test_type == "odds_ratio":
        result += """## Odds Ratio (logistic regression / 2x2 table)

```r
# From logistic regression:
model <- glm(outcome ~ predictor, data = df, family = binomial)
exp(coef(model))       # odds ratios
exp(confint(model))    # confidence intervals

# From 2x2 table:
tbl <- table(df$exposure, df$outcome)
library(epitools)
epitools::oddsratio(tbl)
```
"""
    elif test_type == "r_squared":
        result += """## R² (regression, variance explained)
Interpretation (f²): small = 0.02, medium = 0.15, large = 0.35

```r
model <- lm(outcome ~ predictors, data = df)

# R² and adjusted R²
summary(model)$r.squared
summary(model)$adj.r.squared

# For mixed models (marginal and conditional R²):
MuMIn::r.squaredGLMM(model)

# Cohen's f² from R²:
# f² = R² / (1 - R²)
library(effectsize)
cohens_f_squared(model)
```
"""
    elif test_type == "cohens_f":
        result += """## Cohen's f (ANOVA effect size for power analysis)
Interpretation: small = 0.10, medium = 0.25, large = 0.40

```r
library(effectsize)

model <- aov(score ~ group, data = df)
cohens_f(model)

# Convert from eta-squared:
# f = sqrt(η² / (1 - η²))

# Convert from partial eta-squared:
# f = sqrt(η²p / (1 - η²p))
```
"""

    if values and values != "from_model":
        result += f"\n**Your values:** {values}\n"
        result += "Apply the formulas above with your specific values.\n"

    return result


# ─────────────────────────────────────────────
# NEW TOOLS: Missing Data, Multiple Comparisons, Mediation, Effect Size Conversion
# ─────────────────────────────────────────────


@mcp.tool()
def missing_data_guide(
    mechanism: str = "unknown",
    method: str = "multiple_imputation",
) -> str:
    """Get guidance on handling missing data with R code.

    Args:
        mechanism: Suspected missing data mechanism — 'mcar', 'mar', 'mnar', 'unknown'
        method: Strategy to explain — 'multiple_imputation', 'complete_case', 'single_imputation', 'overview'
    """
    result = "# Missing Data Guide\n\n"

    # Mechanism explanation
    result += "## Missing Data Mechanisms\n"
    result += "| Mechanism | Meaning | Example | Implication |\n"
    result += "|-----------|---------|---------|-------------|\n"
    result += "| **MCAR** | Missingness unrelated to any variable | Lab sample accidentally dropped | Complete case is unbiased (but loses power) |\n"
    result += "| **MAR** | Missingness related to observed variables | Older patients less likely to complete survey | Multiple imputation works well |\n"
    result += "| **MNAR** | Missingness related to the missing value itself | Depressed patients skip depression items | Requires sensitivity analysis or selection models |\n\n"

    if mechanism != "unknown":
        result += f"**Your suspected mechanism:** {mechanism.upper()}\n\n"

    # Diagnosis
    result += "## Diagnosing Missingness\n\n"
    result += "```r\n"
    result += "# Install: install.packages(c('naniar', 'mice', 'VIM'))\n"
    result += "library(naniar)\n\n"
    result += "# Visualize missing data patterns\n"
    result += "vis_miss(df)              # overall missingness heatmap\n"
    result += "gg_miss_var(df)           # missingness by variable\n"
    result += "gg_miss_upset(df)         # co-occurrence of missingness\n\n"
    result += "# Missing data pattern (mice)\n"
    result += "library(mice)\n"
    result += "md.pattern(df, rotate.names = TRUE)\n\n"
    result += "# Little's MCAR test (p > 0.05 supports MCAR)\n"
    result += "naniar::mcar_test(df)\n"
    result += "```\n\n"

    # Method-specific guidance
    if method == "overview" or method == "multiple_imputation":
        result += "## Multiple Imputation (Recommended for MAR)\n\n"
        result += "The gold standard for most missing data situations.\n\n"
        result += "```r\n"
        result += "library(mice)\n\n"
        result += "# 1. Inspect default imputation methods\n"
        result += "ini <- mice(df, maxit = 0)\n"
        result += "ini$method           # PMM for numeric, logreg for binary, polyreg for factor\n"
        result += "ini$predictorMatrix  # which variables predict which\n\n"
        result += "# 2. Run imputation (m = number of imputed datasets)\n"
        result += "imp <- mice(df, m = 20, method = 'pmm', seed = 42, print = FALSE)\n\n"
        result += "# 3. Check convergence\n"
        result += "plot(imp)            # trace plots should mix well\n\n"
        result += "# 4. Analyze each imputed dataset\n"
        result += "fit <- with(imp, lm(outcome ~ predictor1 + predictor2))\n\n"
        result += "# 5. Pool results (Rubin's rules)\n"
        result += "pooled <- pool(fit)\n"
        result += "summary(pooled)\n\n"
        result += "# 6. Pool R-squared\n"
        result += "pool.r.squared(fit)\n"
        result += "```\n\n"

    if method == "overview" or method == "complete_case":
        result += "## Complete Case Analysis\n\n"
        result += "Valid when data is MCAR and missingness is low (< 5%).\n\n"
        result += "```r\n"
        result += "# Remove rows with any NA\n"
        result += "df_complete <- na.omit(df)\n\n"
        result += "# Or for specific variables\n"
        result += "df_complete <- df[complete.cases(df[, c('var1', 'var2')]), ]\n\n"
        result += "# Report: how much data was lost?\n"
        result += "cat('Retained:', nrow(df_complete), 'of', nrow(df),\n"
        result += "    '(', round(nrow(df_complete)/nrow(df)*100, 1), '%)\\n')\n"
        result += "```\n\n"
        result += "**Caution:** Biased if data is MAR/MNAR. Always report how many cases were dropped.\n\n"

    if method == "overview" or method == "single_imputation":
        result += "## Single Imputation (Use with Caution)\n\n"
        result += "Underestimates uncertainty. Only acceptable for covariates with very low missingness.\n\n"
        result += "```r\n"
        result += "# Mean imputation (inflates correlations)\n"
        result += "df$var[is.na(df$var)] <- mean(df$var, na.rm = TRUE)\n\n"
        result += "# Median imputation (better for skewed data)\n"
        result += "df$var[is.na(df$var)] <- median(df$var, na.rm = TRUE)\n\n"
        result += "# Hmisc: smarter single imputation\n"
        result += "library(Hmisc)\n"
        result += "df$var <- impute(df$var, fun = median)\n"
        result += "```\n\n"
        result += "**Warning:** Single imputation does NOT account for imputation uncertainty — standard errors will be too small.\n"

    return result


@mcp.tool()
def multiple_comparisons_guide(
    n_comparisons: int = 3,
    test_context: str = "anova",
) -> str:
    """Get guidance on multiple comparison corrections with R code.

    Args:
        n_comparisons: Number of comparisons being made (default 3)
        test_context: Context — 'anova', 't_tests', 'correlation', 'regression'
    """
    alpha = 0.05
    familywise_error = 1 - (1 - alpha) ** n_comparisons

    result = "# Multiple Comparisons Guide\n\n"
    result += f"**Number of comparisons:** {n_comparisons}\n"
    result += f"**Familywise error rate (uncorrected):** {familywise_error:.3f} "
    result += f"(probability of at least one false positive)\n\n"

    result += "## Correction Methods\n\n"
    result += "| Method | Type | Corrected α | Power | Best For |\n"
    result += "|--------|------|-------------|-------|----------|\n"
    bonf_alpha = alpha / n_comparisons
    result += f"| Bonferroni | FWER | {bonf_alpha:.4f} | Lowest | Few planned comparisons |\n"
    result += f"| Holm | FWER | Stepwise | Better than Bonferroni | General use (dominates Bonferroni) |\n"
    result += f"| Tukey HSD | FWER | — | Moderate | All pairwise means after ANOVA |\n"
    result += f"| Dunnett | FWER | — | Higher | Compare all groups to one control |\n"
    result += f"| Benjamini-Hochberg | FDR | Adaptive | Highest | Many tests (genomics, correlation matrices) |\n\n"

    if test_context == "anova":
        result += "## For ANOVA Post-Hoc Tests\n\n"
        result += "```r\n"
        result += "model <- aov(outcome ~ group, data = df)\n\n"
        result += "# Tukey HSD (all pairwise comparisons)\n"
        result += "TukeyHSD(model)\n\n"
        result += "# Using emmeans (more flexible)\n"
        result += "library(emmeans)\n"
        result += "emm <- emmeans(model, ~ group)\n"
        result += "pairs(emm, adjust = 'tukey')      # Tukey\n"
        result += "pairs(emm, adjust = 'bonferroni')  # Bonferroni\n"
        result += "pairs(emm, adjust = 'holm')        # Holm (recommended default)\n\n"
        result += "# Dunnett (compare all to control)\n"
        result += "contrast(emm, method = 'trt.vs.ctrl', adjust = 'dunnett')\n"
        result += "```\n\n"

    elif test_context == "t_tests":
        result += "## For Multiple t-Tests\n\n"
        result += "```r\n"
        result += "# Built-in pairwise t-tests with correction\n"
        result += "pairwise.t.test(df$score, df$group, p.adjust.method = 'holm')\n\n"
        result += "# Available methods:\n"
        result += '# "holm", "bonferroni", "BH" (Benjamini-Hochberg), "BY", "hochberg", "hommel", "none"\n\n'
        result += "# Manual correction on a vector of p-values\n"
        result += "p_values <- c(0.01, 0.04, 0.03, 0.08)\n"
        result += "p.adjust(p_values, method = 'holm')\n"
        result += "p.adjust(p_values, method = 'BH')\n"
        result += "```\n\n"

    elif test_context == "correlation":
        result += "## For Multiple Correlations\n\n"
        result += "```r\n"
        result += "# Correlation matrix with p-values\n"
        result += "library(Hmisc)\n"
        result += "cor_result <- rcorr(as.matrix(df[, vars]))\n\n"
        result += "# Extract p-values and apply FDR correction\n"
        result += "p_matrix <- cor_result$P\n"
        result += "p_vector <- p_matrix[upper.tri(p_matrix)]\n"
        result += "p_adjusted <- p.adjust(p_vector, method = 'BH')\n\n"
        result += "# Or use psych::corr.test which has built-in adjustment\n"
        result += "library(psych)\n"
        result += "corr.test(df[, vars], adjust = 'BH')\n"
        result += "```\n\n"

    elif test_context == "regression":
        result += "## For Multiple Regression Coefficients\n\n"
        result += "```r\n"
        result += "model <- lm(outcome ~ x1 + x2 + x3 + x4, data = df)\n"
        result += "coefs <- summary(model)$coefficients\n\n"
        result += "# Adjust p-values (exclude intercept)\n"
        result += "p_vals <- coefs[-1, 'Pr(>|t|)']\n"
        result += "p_adjusted <- p.adjust(p_vals, method = 'BH')\n"
        result += "cbind(coefs[-1, ], p_adj = p_adjusted)\n"
        result += "```\n\n"

    result += "## When NOT to Correct\n\n"
    result += "- **Pre-planned contrasts:** If you specified comparisons a priori (not data-driven)\n"
    result += "- **Exploratory analysis:** When generating hypotheses, not testing them\n"
    result += "- **Independent research questions:** Corrections apply within a family of tests, not across unrelated questions\n"

    return result


@mcp.tool()
def mediation_analysis_guide(analysis_type: str = "mediation") -> str:
    """Get a guide for mediation, moderation, or moderated mediation analysis with R code.

    Args:
        analysis_type: Type of analysis — 'mediation', 'moderation', 'moderated_mediation'
    """
    result = "# "

    if analysis_type == "mediation":
        result += "Mediation Analysis Guide\n\n"
        result += "**Path diagram:** X → M → Y (and X → Y direct)\n\n"
        result += "## Approach 1: mediation Package (Bootstrap)\n\n"
        result += "```r\n"
        result += "# install.packages('mediation')\n"
        result += "library(mediation)\n\n"
        result += "# Step 1: Mediator model (M ~ X)\n"
        result += "model_m <- lm(mediator ~ treatment + covariates, data = df)\n\n"
        result += "# Step 2: Outcome model (Y ~ X + M)\n"
        result += "model_y <- lm(outcome ~ treatment + mediator + covariates, data = df)\n\n"
        result += "# Step 3: Estimate mediation effects (bootstrap)\n"
        result += "med_result <- mediate(model_m, model_y,\n"
        result += "                      treat = 'treatment', mediator = 'mediator',\n"
        result += "                      boot = TRUE, sims = 5000, seed = 42)\n"
        result += "summary(med_result)\n"
        result += "plot(med_result)\n"
        result += "```\n\n"
        result += "**Key output:**\n"
        result += "- **ACME** (Average Causal Mediation Effect) = indirect effect\n"
        result += "- **ADE** (Average Direct Effect) = direct effect\n"
        result += "- **Total Effect** = ACME + ADE\n"
        result += "- **Prop. Mediated** = ACME / Total\n\n"

        result += "## Approach 2: lavaan SEM (Recommended for Complex Models)\n\n"
        result += "```r\n"
        result += "library(lavaan)\n\n"
        result += "model <- '\n"
        result += "  # Direct effects\n"
        result += "  mediator ~ a * treatment\n"
        result += "  outcome  ~ b * mediator + c * treatment\n\n"
        result += "  # Indirect and total effects\n"
        result += "  indirect := a * b\n"
        result += "  total    := c + a * b\n"
        result += "'\n\n"
        result += "fit <- sem(model, data = df, se = 'bootstrap', bootstrap = 5000)\n"
        result += "parameterEstimates(fit, boot.ci.type = 'bca.simple',\n"
        result += "                   standardized = TRUE)\n"
        result += "```\n\n"

    elif analysis_type == "moderation":
        result += "Moderation Analysis Guide\n\n"
        result += "**Concept:** The effect of X on Y depends on the level of a moderator W.\n\n"
        result += "## Interaction Approach\n\n"
        result += "```r\n"
        result += "# Fit model with interaction term\n"
        result += "model <- lm(outcome ~ predictor * moderator, data = df)\n"
        result += "summary(model)\n\n"
        result += "# Significant predictor:moderator interaction = moderation is present\n"
        result += "```\n\n"

        result += "## Probing the Interaction\n\n"
        result += "```r\n"
        result += "# install.packages('interactions')\n"
        result += "library(interactions)\n\n"
        result += "# Simple slopes analysis\n"
        result += "sim_slopes(model, pred = predictor, modx = moderator,\n"
        result += "           jnplot = TRUE)  # Johnson-Neyman plot\n\n"
        result += "# Interaction plot\n"
        result += "interact_plot(model, pred = predictor, modx = moderator,\n"
        result += "              interval = TRUE, int.width = 0.95)\n"
        result += "```\n\n"

        result += "## Johnson-Neyman Technique\n\n"
        result += "Identifies the exact range of the moderator where the effect of X on Y is significant.\n\n"
        result += "```r\n"
        result += "johnson_neyman(model, pred = predictor, modx = moderator, alpha = 0.05)\n"
        result += "```\n\n"

    elif analysis_type == "moderated_mediation":
        result += "Moderated Mediation Guide\n\n"
        result += "**Concept:** The indirect effect (X → M → Y) varies across levels of a moderator W.\n\n"
        result += "## Using mediation Package\n\n"
        result += "```r\n"
        result += "library(mediation)\n\n"
        result += "# Models with interaction\n"
        result += "model_m <- lm(mediator ~ treatment * moderator, data = df)\n"
        result += "model_y <- lm(outcome ~ mediator + treatment * moderator, data = df)\n\n"
        result += "# Conditional mediation at different moderator levels\n"
        result += "med_low  <- mediate(model_m, model_y, treat = 'treatment',\n"
        result += "                    mediator = 'mediator', covariates = list(moderator = -1),\n"
        result += "                    boot = TRUE, sims = 5000)\n"
        result += "med_high <- mediate(model_m, model_y, treat = 'treatment',\n"
        result += "                    mediator = 'mediator', covariates = list(moderator = 1),\n"
        result += "                    boot = TRUE, sims = 5000)\n\n"
        result += "# Test moderated mediation\n"
        result += "test.modmed(med_low, list(moderator = -1), list(moderator = 1))\n"
        result += "```\n\n"

        result += "## Using lavaan (Conditional Indirect Effects)\n\n"
        result += "```r\n"
        result += "library(lavaan)\n\n"
        result += "model <- '\n"
        result += "  mediator ~ a1*treatment + a2*moderator + a3*treatment:moderator\n"
        result += "  outcome  ~ b*mediator + c*treatment\n\n"
        result += "  # Conditional indirect at moderator = mean +/- 1 SD\n"
        result += "  ind_low  := (a1 + a3*(-1)) * b\n"
        result += "  ind_high := (a1 + a3*(1)) * b\n"
        result += "  index_mm := a3 * b   # index of moderated mediation\n"
        result += "'\n\n"
        result += "fit <- sem(model, data = df, se = 'bootstrap', bootstrap = 5000)\n"
        result += "parameterEstimates(fit, boot.ci.type = 'bca.simple')\n"
        result += "```\n\n"

    else:
        return f"Unknown analysis type: '{analysis_type}'. Use 'mediation', 'moderation', or 'moderated_mediation'."

    result += "## Reporting\n\n"
    result += "- Always report confidence intervals (bootstrapped, not Sobel)\n"
    result += "- Report both unstandardized and standardized effects\n"
    result += "- State the number of bootstrap samples used\n"
    result += "- For mediation: report total, direct, and indirect effects\n"

    return result


@mcp.tool()
def convert_effect_sizes(
    from_type: str,
    to_type: str,
    value: float,
) -> str:
    """Convert between effect size metrics and get interpretation benchmarks.

    Args:
        from_type: Source metric — 'd', 'r', 'eta_squared', 'f', 'f_squared', 'odds_ratio', 'log_odds'
        to_type: Target metric — 'd', 'r', 'eta_squared', 'f', 'f_squared', 'odds_ratio', 'log_odds'
        value: The numeric value to convert
    """
    from_type = from_type.lower().replace(" ", "_").replace("-", "_")
    to_type = to_type.lower().replace(" ", "_").replace("-", "_")

    benchmarks = {
        "d": {"small": 0.2, "medium": 0.5, "large": 0.8},
        "r": {"small": 0.1, "medium": 0.3, "large": 0.5},
        "eta_squared": {"small": 0.01, "medium": 0.06, "large": 0.14},
        "f": {"small": 0.10, "medium": 0.25, "large": 0.40},
        "f_squared": {"small": 0.02, "medium": 0.15, "large": 0.35},
        "odds_ratio": {"small": 1.5, "medium": 2.5, "large": 4.3},
        "log_odds": {"small": 0.41, "medium": 0.92, "large": 1.46},
    }

    # Convert everything to Cohen's d first, then to target
    try:
        # Step 1: Convert from source to d
        if from_type == "d":
            d = value
        elif from_type == "r":
            d = 2 * value / math.sqrt(1 - value ** 2)
        elif from_type == "eta_squared":
            d = 2 * math.sqrt(value / (1 - value))
        elif from_type == "f":
            d = 2 * value  # for two groups; approximate
        elif from_type == "f_squared":
            d = 2 * math.sqrt(value)
        elif from_type == "odds_ratio":
            d = math.log(value) * math.sqrt(3) / math.pi
        elif from_type == "log_odds":
            d = value * math.sqrt(3) / math.pi
        else:
            return f"Unknown source type: '{from_type}'. Use: d, r, eta_squared, f, f_squared, odds_ratio, log_odds"

        # Step 2: Convert from d to target
        if to_type == "d":
            converted = d
        elif to_type == "r":
            converted = d / math.sqrt(d ** 2 + 4)
        elif to_type == "eta_squared":
            converted = d ** 2 / (d ** 2 + 4)
        elif to_type == "f":
            converted = d / 2
        elif to_type == "f_squared":
            converted = (d / 2) ** 2
        elif to_type == "odds_ratio":
            converted = math.exp(d * math.pi / math.sqrt(3))
        elif to_type == "log_odds":
            converted = d * math.pi / math.sqrt(3)
        else:
            return f"Unknown target type: '{to_type}'. Use: d, r, eta_squared, f, f_squared, odds_ratio, log_odds"

    except (ValueError, ZeroDivisionError) as e:
        return f"Conversion error: {e}. Check that your value ({value}) is valid for {from_type}."

    result = "# Effect Size Conversion\n\n"
    result += f"**{from_type}** = {value} → **{to_type}** = {converted:.4f}\n\n"

    # Formula
    result += f"## Formula\n"
    result += f"`{from_type}` → `d` → `{to_type}`\n\n"

    # Interpretation
    if to_type in benchmarks:
        b = benchmarks[to_type]
        result += "## Interpretation (Cohen's Benchmarks)\n"
        result += f"| Size | {to_type} |\n|------|-------|\n"
        for label, threshold in b.items():
            result += f"| {label.capitalize()} | {threshold} |\n"
        result += f"\n**Your value ({converted:.4f}):** "
        if abs(converted) < b["small"]:
            result += "negligible\n"
        elif abs(converted) < b["medium"]:
            result += "small\n"
        elif abs(converted) < b["large"]:
            result += "medium\n"
        else:
            result += "large\n"

    # R code equivalent
    result += "\n## R Code (effectsize package)\n\n"
    result += "```r\n"
    result += "library(effectsize)\n"
    r_conversions = {
        ("d", "r"): f"d_to_r(d = {value})",
        ("r", "d"): f"r_to_d(r = {value})",
        ("d", "odds_ratio"): f"d_to_oddsratio(d = {value})",
        ("odds_ratio", "d"): f"oddsratio_to_d(OR = {value})",
        ("eta_squared", "f"): f"eta2_to_f(eta2 = {value})",
        ("f", "eta_squared"): f"f_to_eta2(f = {value})",
        ("d", "eta_squared"): f"d_to_r(d = {value})^2  # approximate",
    }
    key = (from_type, to_type)
    if key in r_conversions:
        result += r_conversions[key] + "\n"
    else:
        result += f"# Convert via: {from_type} -> d -> {to_type}\n"
        result += f"# Use d_to_r(), r_to_d(), d_to_oddsratio(), eta2_to_f(), etc.\n"
    result += "```\n"

    return result


# ═══════════════════════════════════════════════
# RESOURCES
# ═══════════════════════════════════════════════

@mcp.resource("stats://knowledge-base")
def get_knowledge_base() -> str:
    """Complete statistics knowledge base — all tests, categories, and decision guidance."""
    result = "# Statistics Knowledge Base\n\n"
    result += "## Decision Guide\n\n"
    result += "| Outcome | Predictor | Groups | Normal? | → Test |\n"
    result += "|---------|-----------|--------|---------|--------|\n"
    result += "| Continuous | Categorical | 2 (indep) | Yes | Welch's t-test |\n"
    result += "| Continuous | Categorical | 2 (indep) | No | Mann-Whitney U |\n"
    result += "| Continuous | Categorical | 2 (paired) | Yes | Paired t-test |\n"
    result += "| Continuous | Categorical | 2 (paired) | No | Wilcoxon signed-rank |\n"
    result += "| Continuous | Categorical | 3+ (indep) | Yes | One-way ANOVA |\n"
    result += "| Continuous | Categorical | 3+ (indep) | No | Kruskal-Wallis |\n"
    result += "| Continuous | Categorical | 3+ (paired) | Yes | RM ANOVA |\n"
    result += "| Continuous | Continuous | — | Yes | Pearson r / Linear reg |\n"
    result += "| Continuous | Mixed | — | Yes | Multiple regression |\n"
    result += "| Binary | Any | — | — | Logistic regression |\n"
    result += "| Ordinal | Any | — | — | Ordinal regression |\n"
    result += "| Count | Any | — | — | Poisson / Neg binomial |\n"
    result += "| Time-to-event | Any | — | — | Cox regression |\n"
    result += "| Categorical | Categorical | — | — | Chi-square |\n"
    result += "| Categorical | Categorical | small n | — | Fisher's exact test |\n"
    result += "| Continuous | Mixed | — | Yes | ANCOVA / Multiple reg |\n"
    result += "| Multi-continuous | Categorical | 2+ | Yes | MANOVA |\n"
    result += "| Continuous | Categorical | 3+ (indep) | Unequal var | Welch's ANOVA |\n"
    result += "| Nested/Hierarchical | Any | — | — | Mixed model (lmer) |\n\n"

    for key, test in STATISTICAL_TESTS.items():
        result += f"### {test['name']} (`{key}`)\n"
        result += f"{test['purpose']}\n\n"

    return result


@mcp.resource("stats://r-packages")
def get_r_packages_reference() -> str:
    """Complete R packages reference for statistical analysis."""
    result = "# R Packages for Statistical Analysis\n\n"
    for name, pkg in sorted(R_PACKAGES_DB.items()):
        result += f"## {pkg['name']}\n"
        result += f"**Purpose:** {pkg['purpose']}\n"
        result += f"**Install:** `{pkg['install']}`\n"
        result += f"**Use Case:** {pkg['use_case']}\n"
        result += "**Key Functions:**\n"
        for func in pkg["key_functions"]:
            result += f"  - `{func}`\n"
        result += "\n"
    return result


@mcp.resource("stats://sample-sizes")
def get_sample_size_guide() -> str:
    """Sample size rules of thumb for common statistical tests."""
    result = "# Sample Size Guidelines\n\n"
    for test, guideline in SAMPLE_SIZE_GUIDELINES.items():
        result += f"## {test.replace('_', ' ').title()}\n{guideline}\n\n"
    return result


# ═══════════════════════════════════════════════
# PROMPTS
# ═══════════════════════════════════════════════

@mcp.prompt()
def research_analysis_workflow(
    research_question: str,
    study_design: str = "observational",
    data_description: str = "not specified",
) -> str:
    """Guide through a complete research analysis workflow from question to results.

    Args:
        research_question: The main research question
        study_design: Type of study (observational, experimental, longitudinal, etc.)
        data_description: Brief description of the data
    """
    return f"""You are a senior biostatistician helping a researcher with their analysis.

Research Question: {research_question}
Study Design: {study_design}
Data: {data_description}

Walk through these steps systematically:

1. **Clarify the Research Question** — Identify the DV, IV(s), and the nature of the hypothesis.

2. **Recommend Statistical Approach** — Use the select_statistical_test tool to recommend the appropriate test based on variable types and study design.

3. **Check Assumptions** — Use check_assumptions to provide assumption-checking R code.

4. **Generate Analysis Script** — Use generate_analysis_script to create a complete R script.

5. **Interpret Results** — Explain how to interpret the output, including effect sizes and practical significance.

6. **Report Results** — Provide APA-style reporting templates.

Be specific, practical, and always provide working R code. Ask clarifying questions if the design is ambiguous."""


@mcp.prompt()
def statistical_test_selection() -> str:
    """Interactive guide to help choose the right statistical test."""
    return """You are a statistics consultant helping a researcher choose the right statistical test.

Ask the following questions one at a time:

1. What is your dependent/outcome variable? What type is it? (continuous, binary, ordinal, count, time-to-event)
2. What are your independent/predictor variables? What type? (categorical, continuous, both)
3. How many groups are you comparing? (if applicable)
4. Are observations independent or paired/repeated?
5. Is your data approximately normally distributed? (or n > 30 per group?)
6. What is your approximate sample size?

After gathering this information, use the select_statistical_test tool to provide a detailed recommendation with R code.

Also mention: assumptions to check, effect size to report, and the nonparametric alternative if assumptions fail."""


@mcp.prompt()
def r_package_recommendation(task: str = "") -> str:
    """Get R package recommendations for a specific analysis task.

    Args:
        task: What analysis task you need packages for
    """
    return f"""You are an R programming expert. The researcher needs package recommendations.

Task: {task if task else "Ask what analysis they need to do."}

Use the recommend_r_packages and get_r_package_info tools to provide:
1. The best packages for the task
2. Installation instructions
3. Key functions they'll need
4. A minimal working example

Prioritize the tidyverse ecosystem and modern, well-maintained packages."""


# ═══════════════════════════════════════════════
# RUN SERVER
# ═══════════════════════════════════════════════

if __name__ == "__main__":
    mcp.run(transport="stdio")
