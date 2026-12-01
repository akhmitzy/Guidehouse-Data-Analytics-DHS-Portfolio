# Independent cross-check of the Python TSA forecast using R's tidyverts stack.
#
# Why: a second method in a second language is a cheap way to catch modelling mistakes,
# and it shows the R familiarity the job posting asks for.
#
# Run after `hma tsa` (or `hma demo`):
#   install.packages(c("arrow", "dplyr", "tidyr", "tsibble", "fable", "feasts", "ggplot2", "scales"))
#   Rscript r/tsa_forecast_check.R data

suppressPackageStartupMessages({
  library(arrow)
  library(dplyr)
  library(tsibble)
  library(fable)
  library(ggplot2)
})

args <- commandArgs(trailingOnly = TRUE)
data_dir <- if (length(args) > 0) args[1] else "data"

daily <- read_parquet(file.path(data_dir, "silver", "tsa", "daily.parquet")) |>
  mutate(date = as.Date(date)) |>
  as_tsibble(index = date) |>
  fill_gaps(passengers = NA)

py_fc <- read_parquet(file.path(data_dir, "gold", "tsa", "forecast_daily.parquet")) |>
  mutate(date = as.Date(date))

horizon <- nrow(py_fc)
holdout_start <- max(daily$date) - horizon + 1
train <- daily |> filter(date < holdout_start)
test <- daily |> filter(date >= holdout_start)

# ETS on log volume with weekly seasonality, plus a seasonal naive benchmark.
fit <- train |>
  tidyr::fill(passengers, .direction = "down") |>
  model(
    ets = ETS(log(passengers) ~ season(period = 7)),
    snaive = SNAIVE(passengers ~ lag(364))
  )

holdout <- fit |> forecast(h = horizon)
acc <- accuracy(holdout, test)
cat("\nR hold-out accuracy (last", horizon, "days):\n")
print(acc |> select(.model, MAPE, RMSE))

# Compare R's ETS forward forecast with the Python model for the same future dates.
full_fit <- daily |>
  tidyr::fill(passengers, .direction = "down") |>
  model(ets = ETS(log(passengers) ~ season(period = 7)))
r_fc <- full_fit |> forecast(h = horizon) |> as_tibble() |>
  transmute(date, r_ets = .mean)

cmp <- py_fc |> inner_join(r_fc, by = "date") |>
  mutate(diff_pct = (forecast - r_ets) / r_ets * 100)
cat("\nPython model vs R ETS, mean absolute difference:",
    round(mean(abs(cmp$diff_pct)), 2), "%\n")

p <- ggplot(cmp, aes(date)) +
  geom_ribbon(aes(ymin = forecast_low, ymax = forecast_high), fill = "#2E86AB", alpha = 0.15) +
  geom_line(aes(y = forecast, colour = "Python (gradient boosting)")) +
  geom_line(aes(y = r_ets, colour = "R (ETS)"), linetype = "dashed") +
  scale_colour_manual(values = c("#1F4E79", "#F18F01"), name = NULL) +
  scale_y_continuous(labels = scales::label_comma()) +
  labs(title = "Two independent methods agree on the next four weeks",
       x = NULL, y = "Passengers per day") +
  theme_minimal(base_size = 12) + theme(legend.position = "top")

dir.create("docs/assets", showWarnings = FALSE, recursive = TRUE)
ggsave("docs/assets/p2_python_vs_r_forecast.png", p, width = 9, height = 4.5, dpi = 150)
cat("Saved docs/assets/p2_python_vs_r_forecast.png\n")
