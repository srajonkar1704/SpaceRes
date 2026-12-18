library(tidyverse)
library(janitor)
library(skimr)

data <- read.csv("../data/raw/Habitability-PHL-EC-Dataset/PHL-EC.csv")
data <- clean_names(data)
library(naniar)

dim(data)
names(data)
head(data)

table(data$p_habitable, useNA = "ifany")
unique(data$p_habitable)

data %>%
  count(p_habitable, p_zone_class)

data %>%
  count(p_habitable, p_mass_class)

data %>%
  count(p_habitable, p_habitable_class)

data %>%
  filter(p_habitable == 1) %>%
  select(
    p_name,
    p_mass_eu,
    p_radius_eu,
    p_sem_major_axis_au,
    s_luminosity_su,
    p_zone_class,
    p_mass_class,
    p_habitable_class
  ) %>%
  arrange(p_radius_eu)

grep(
  "habitable|zone|radius_limit|mass_limit|flux",
  names(data),
  value = TRUE,
  ignore.case = TRUE
)


data %>%
  mutate(
    size_criteria = (
      (p_radius_eu >= 0.5 & p_radius_eu <= 2.5) |
        (p_mass_eu >= 0.1 & p_mass_eu <= 10)
    ),
    warm_zone = p_zone_class == "Warm"
  ) %>%
  count(p_habitable, warm_zone, size_criteria)

data %>%
  filter(p_habitable == 1) %>%
  mutate(
    size_criteria = (
      (p_radius_eu >= 0.5 & p_radius_eu <= 2.5) |
        (p_mass_eu >= 0.1 & p_mass_eu <= 10)
    )
  ) %>%
  filter(!size_criteria | p_zone_class != "Warm") %>%
  select(
    p_name,
    p_mass_eu,
    p_radius_eu,
    p_zone_class,
    p_habitable_class
  )

data %>%
  filter(p_name == "K2-3 d") %>%
  select(
    p_name,
    p_habitable,
    p_habitable_class,
    p_zone_class,
    p_mass_class,
    p_mass_eu,
    p_radius_eu
  )


negative_candidates <- data %>%
  mutate(
    size_criteria = (
      (p_radius_eu >= 0.5 & p_radius_eu <= 2.5) |
        (p_mass_eu >= 0.1 & p_mass_eu <= 10)
    )
  ) %>%
  filter(
    p_habitable == 0,
    p_zone_class == "Warm",
    size_criteria == TRUE
  )

negative_candidates %>%
  select(
    p_name,
    s_name,
    p_mass_eu,
    p_radius_eu,
    p_zone_class,
    p_mass_class,
    p_habitable_class,
    p_hzd,
    p_hzc,
    p_hza,
    p_hzi
  )

negative_candidates %>%
  summarise(
    total = n(),
    unique_host_stars = n_distinct(s_name),
    median_mass = median(p_mass_eu, na.rm = TRUE),
    median_radius = median(p_radius_eu, na.rm = TRUE)
  )

data %>%
  count(p_habitable, p_mass_class) %>%
  arrange(p_habitable, desc(n))

data %>%
  count(p_habitable, p_habitable_class) %>%
  arrange(p_habitable, desc(n))


names(data)[
  grepl("mass|radius|limit|est", names(data),
        ignore.case = TRUE)
]

negative_candidates %>%
  select(
    p_name,
    p_mass_eu,
    p_radius_eu,
    p_mass_class,
    p_mass_limit,
    p_radius_limit
  )



negative_candidates %>%
  select(
    p_name,
    p_mass_eu,
    p_min_mass_eu,
    p_max_mass_eu,
    p_radius_eu,
    p_mass_class
  )

data %>%
  summarise(
    mass_missing = sum(is.na(p_mass_eu)),
    min_mass_missing = sum(is.na(p_min_mass_eu)),
    max_mass_missing = sum(is.na(p_max_mass_eu)),
    radius_missing = sum(is.na(p_radius_eu))
  )


data %>%
  mutate(
    size_group = case_when(
      p_radius_eu <= 1.6 ~ "Radius <= 1.6",
      p_radius_eu <= 2.5 ~ "Radius 1.6-2.5",
      p_radius_eu > 2.5 ~ "Radius > 2.5",
      TRUE ~ "Missing"
    )
  ) %>%
  count(p_habitable, p_mass_class, size_group)

data %>%
  group_by(p_habitable) %>%
  summarise(
    mass_min = min(p_mass_eu, na.rm = TRUE),
    mass_median = median(p_mass_eu, na.rm = TRUE),
    mass_max = max(p_mass_eu, na.rm = TRUE),
    radius_median = median(p_radius_eu, na.rm = TRUE)
  )


data %>%
  group_by(p_habitable) %>%
  summarise(
    hzd_min = min(p_hzd, na.rm = TRUE),
    hzd_median = median(p_hzd, na.rm = TRUE),
    hzd_max = max(p_hzd, na.rm = TRUE),
    hzd_missing = sum(is.na(p_hzd))
  )

data %>%
  filter(p_habitable == 1) %>%
  select(
    p_name,
    p_habitable,
    p_radius_eu,
    p_mass_eu,
    p_mass_class,
    p_zone_class,
    p_hzd
  ) %>%
  arrange(p_hzd)


data %>%
  filter(p_habitable == 0) %>%
  arrange(desc(p_hzd)) %>%
  select(
    p_name,
    s_name,
    p_hzd,
    p_hzc,
    p_hza,
    p_zone_class
  ) %>%
  head(10)