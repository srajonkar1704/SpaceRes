library(tidyverse)
library(janitor)
library(skimr)

data <- read.csv("../data/raw/Habitability-PHL-EC-Dataset/PHL-EC.csv")
data <- clean_names(data)

dim(data)
head(data)
names(data)
glimpse(data)
skim(data)

colSums(is.na(data))
library(naniar)
gg_miss_var(data)


table(data$p_habitable ,useNA = 'ifany')
prop.table(table(data$p_habitable))*100

table(data$p_habitable , data$p_habitable_class , useNA = "ifany")

data %>%
  filter(p_habitable > 0) %>%
  select(
    p_name,
    p_habitable,
    p_habitable_class,
    p_zone_class,
    p_mass_class,
    p_composition_class
  )

data %>%
  summarise(
    across(
      where(is.numeric),
      ~ n_distinct(.x, na.rm = TRUE)
    )
  )

ggplot(data, aes(x = p_mass_eu)) +
  geom_histogram(bins = 50) +
  theme_minimal()

ggplot(data, aes(x = log10(p_mass_eu))) +
  geom_histogram(bins = 50) +
  theme_minimal()

data %>%
  group_by(s_name) %>%
  summarise(
    planets = n(),
    habitable_planets = sum(p_habitable > 0)
  ) %>%
  summarise(
    total_stars = n(),
    multiple_planet_systems = sum(planets > 1),
    stars_with_habitable_planets = sum(habitable_planets > 0)
  )


table(data$p_zone_class , data$p_habitable)
table(data$p_mass_class , data$p_habitable )
table(data$p_composition_class , data$p_habitable )

data %>%
  filter(
    p_habitable == 1,
    p_habitable_class == "non-habitable"
  ) %>%
  select(
    p_name,
    p_habitable,
    p_habitable_class,
    p_zone_class,
    p_mass_class,
    p_composition_class
  )

summary(data$p_mass_eu)

quantile(
  data$p_mass_eu,
  probs = c(0, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1),
  na.rm = TRUE
)

ggplot(
  data,
  aes(x = p_mass_eu, fill = factor(p_habitable))
) +
  geom_histogram(bins = 50, position = "identity", alpha = 0.5) +
  scale_x_log10() +
  theme_minimal() +
  labs(
    x = "Planetary mass (Earth masses, log scale)",
    fill = "Potentially habitable"
  )

print(n= 47 ,data %>%
  group_by(s_name) %>%
  summarise(
    total_planets = n(),
    positive_planets = sum(p_habitable == 1)
  ) %>%
  filter(positive_planets > 0) %>%
  arrange(desc(positive_planets)))

data %>%
  filter(p_mass_eu <= 0 | is.na(p_mass_eu)) %>%
  select(p_name, p_mass_eu)

data %>%
  filter(p_mass_eu > 0) %>%
  ggplot(aes(x = p_mass_eu, fill = factor(p_habitable))) +
  geom_histogram(bins = 50, alpha = 0.5) +
  scale_x_log10() +
  theme_minimal()

data %>%
  filter(p_habitable == 1) %>%
  count(p_mass_class, .drop = FALSE)

data %>%
  group_by(p_habitable) %>%
  summarise(
    count = n(),
    mean_mass = mean(p_mass_eu, na.rm = TRUE),
    median_mass = median(p_mass_eu, na.rm = TRUE),
    min_mass = min(p_mass_eu, na.rm = TRUE),
    max_mass = max(p_mass_eu, na.rm = TRUE)
  )

data %>%
  group_by(p_habitable) %>%
  summarise(
    count = n(),
    mean_temperature = mean(s_teff_k, na.rm = TRUE),
    median_temperature = median(s_teff_k, na.rm = TRUE)
  )

data %>%
  group_by(s_name) %>%
  summarise(
    total_planets = n(),
    positive_planets = sum(p_habitable == 1)
  ) %>%
  filter(positive_planets > 0) %>%
  count(positive_planets)


data %>%
  filter(p_mass_eu > 0) %>%
  ggplot(aes(
    x = factor(p_habitable),
    y = p_mass_eu
  )) +
  geom_boxplot() +
  scale_y_log10() +
  theme_minimal() +
  labs(
    x = "Potentially habitable",
    y = "Planetary mass (Earth masses, log scale)"
  )

data %>%
  ggplot(aes(
    x = factor(p_habitable),
    y = s_teff_k
  )) +
  geom_boxplot() +
  theme_minimal() +
  labs(
    x = "Potentially habitable",
    y = "Stellar temperature (K)"
  )

data %>%
  group_by(p_habitable) %>%
  summarise(
    count = n(),
    mean_luminosity = mean(s_luminosity_su, na.rm = TRUE),
    median_luminosity = median(s_luminosity_su, na.rm = TRUE)
  )
  
data %>%
  group_by(p_habitable) %>%
  summarise(
    count = n(),
    missing = sum(is.na(s_mass_su)),
    mean_mass = mean(s_mass_su, na.rm = TRUE),
    median_mass = median(s_mass_su, na.rm = TRUE),
    min_mass = min(s_mass_su, na.rm = TRUE),
    max_mass = max(s_mass_su, na.rm = TRUE)
  )

ggplot(data, aes(
  x = factor(p_habitable),
  y = s_mass_su,
  fill = factor(p_habitable)
)) +
  geom_boxplot() +
  labs(
    x = "PHL classification",
    y = "Stellar mass (solar masses)"
  ) +
  theme_minimal()


ggplot(data, aes(
  x = s_mass_su,
  y = s_luminosity_su,
  color = factor(p_habitable)
)) +
  geom_point(alpha = 0.5) +
  scale_y_log10() +
  theme_minimal()

data %>%
  group_by(p_habitable) %>%
  summarise(
    count = n(),
    mean_radius = mean(p_radius_eu, na.rm = TRUE),
    median_radius = median(p_radius_eu, na.rm = TRUE),
    min_radius = min(p_radius_eu, na.rm = TRUE),
    max_radius = max(p_radius_eu, na.rm = TRUE)
  )

ggplot(data, aes(
  x = factor(p_habitable),
  y = p_radius_eu,
  fill = factor(p_habitable)
)) +
  geom_boxplot() +
  theme_minimal() +
  labs(
    x = "PHL classification",
    y = "Planetary radius (Earth radii)"
  )

ggplot(data, aes(
  x = p_mass_eu,
  y = p_radius_eu,
  color = factor(p_habitable)
)) +
  geom_point(alpha = 0.5) +
  scale_x_log10() +
  scale_y_log10() +
  theme_minimal()

data %>%
  group_by(p_habitable) %>%
  summarise(
    count = n(),
    mean_distance = mean(p_sem_major_axis_au, na.rm = TRUE),
    median_distance = median(p_sem_major_axis_au, na.rm = TRUE),
    min_distance = min(p_sem_major_axis_au, na.rm = TRUE),
    max_distance = max(p_sem_major_axis_au, na.rm = TRUE)
  )

ggplot(data, aes(
  x = factor(p_habitable),
  y = p_sem_major_axis_au,
  fill = factor(p_habitable)
)) +
  geom_boxplot() +
  scale_y_log10() +
  theme_minimal()

ggplot(data, aes(
  x = p_sem_major_axis_au,
  y = s_luminosity_su,
  color = factor(p_habitable)
)) +
  geom_point(alpha = 0.5) +
  scale_x_log10() +
  scale_y_log10() +
  theme_minimal()

features <- data %>%
  select(
    p_mass_eu,
    p_radius_eu,
    p_sem_major_axis_au,
    s_mass_su,
    s_teff_k,
    s_luminosity_su
  )

cor_matrix <- cor(
  features,
  use = "pairwise.complete.obs",
  method = "spearman"
)

round(cor_matrix, 2)

possible_leakage <- c(
  "p_habitable_class",
  "p_zone_class",
  "p_mass_class",
  "p_composition_class",
  "p_hzd",
  "p_hzc",
  "p_hza",
  "p_hzi",
  "p_esi",
  "p_int_esi",
  "p_surf_esi"
)