
base_url <- "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

query <- "SELECT column_name, datatype
          FROM TAP_SCHEMA.columns
          WHERE table_name = 'pscomppars'"


url <- paste0(
  base_url,
  "?query=",
  URLencode(query, reserved = TRUE),
  "&format=csv"
)


schema <- read.csv(url)


View(schema)


head(schema,30)

# Search for relevant planetary and stellar parameters
patterns <- c(
  "pl_name",
  "hostname",
  "pl_bmass",
  "pl_rade",
  "pl_dens",
  "pl_orbper",
  "pl_orbsmax",
  "pl_orbeccen",
  "st_teff",
  "st_mass",
  "st_rad",
  "st_lum",
  "st_met",
  "sy_dist",
  "sy_vmag"
)

relevant_columns <- schema[
  sapply(schema$column_name, function(x) {
    any(grepl(paste(patterns, collapse = "|"), x))
  }),
]

View(relevant_columns)

uncertainty_columns <- schema[
  grepl("err1|err2", schema$column_name),
]

View(uncertainty_columns)

# Select uncertainty fields for our research variables
uncertainty_columns <- schema[
  grepl(
    "pl_bmass|pl_rade|pl_dens|pl_orbper|pl_orbsmax|pl_orbeccen|st_teff|st_mass|st_rad|st_lum|st_met",
    schema$column_name
  ) &
    grepl("err1|err2", schema$column_name),
]

print(uncertainty_columns)

measurement_columns <- schema[
  grepl(
    "pl_name|hostname|pl_bmass|pl_rade|pl_dens|pl_orbper|pl_orbsmax|pl_orbeccen|st_teff|st_mass|st_rad|st_lum|st_met|sy_dist|sy_vmag",
    schema$column_name
  ),
]

print(measurement_columns)

# Columns we want to retrieve
requested_columns <- c(
  # Planet identification
  "pl_name",
  "hostname",
  
  # Planetary properties
  "pl_bmasse",
  "pl_bmasseerr1",
  "pl_bmasseerr2",
  "pl_bmasselim",
  "pl_rade",
  "pl_radeerr1",
  "pl_radeerr2",
  "pl_radelim",
  "pl_dens",
  "pl_denserr1",
  "pl_denserr2",
  
  # Orbital properties
  "pl_orbper",
  "pl_orbpererr1",
  "pl_orbpererr2",
  "pl_orbsmax",
  "pl_orbsmaxerr1",
  "pl_orbsmaxerr2",
  "pl_orbeccen",
  "pl_orbeccenerr1",
  "pl_orbeccenerr2",
  
  # Stellar properties
  "st_teff",
  "st_tefferr1",
  "st_tefferr2",
  "st_mass",
  "st_masserr1",
  "st_masserr2",
  "st_rad",
  "st_raderr1",
  "st_raderr2",
  "st_lum",
  "st_lumerr1",
  "st_lumerr2",
  "st_met",
  "st_meterr1",
  "st_meterr2",
  
  # Distance and observational brightness
  "sy_dist",
  "sy_disterr1",
  "sy_disterr2",
  "sy_vmag",
  
  # Additional potentially useful parameters
  "pl_eqt",
  "pl_insol",
  "st_age",
  "sy_snum",
  "sy_pnum"
)

# Keep only columns that actually exist
selected_columns <- intersect(
  requested_columns,
  schema$column_name
)

# Identify any requested columns that aren't available
setdiff(requested_columns, selected_columns)

# Construct SQL query
query <- paste(
  "SELECT",
  paste(selected_columns, collapse = ", "),
  "FROM pscomppars"
)

# Send query to NASA
url <- paste0(
  base_url,
  "?query=",
  URLencode(query, reserved = TRUE),
  "&format=csv"
)

# Download data into R
planet_data <- read.csv(
  url,
  stringsAsFactors = FALSE
)

# Number of rows and columns
dim(planet_data)

# First few records
head(planet_data)

# Column names
colnames(planet_data)

# Missing values per column
colSums(is.na(planet_data))

write.csv(
  planet_data,
  "NASA_exoplanet_dataset.csv",
  row.names = FALSE
)

dim(planet_data)

head(planet_data)

sum(duplicated(planet_data$pl_name))

# Check which important observational columns are missing
observational_columns <- c(
  "sy_jmag",
  "sy_vmag",
  "sy_dist",
  "pl_trandep",
  "pl_trandur",
  "pl_tranmid",
  "pl_eqt",
  "pl_rade",
  "pl_bmasse",
  "st_rad"
)

setdiff(observational_columns, colnames(planet_data))

additional_query <- paste(
  "SELECT pl_name,",
  paste(additional_columns, collapse = ", "),
  "FROM pscomppars"
)

additional_url <- paste0(
  base_url,
  "?query=",
  URLencode(additional_query, reserved = TRUE),
  "&format=csv"
)

additional_data <- read.csv(
  additional_url,
  stringsAsFactors = FALSE
)

dim(additional_data)
head(additional_data)

sum(duplicated(additional_data$pl_name))

planet_data <- merge(
  planet_data,
  additional_data,
  by = "pl_name",
  all.x = TRUE,
  sort = FALSE
)

dim(planet_data)

colnames(planet_data)[
  colnames(planet_data) %in% additional_columns
]



tsm_columns <- c(
  "pl_rade",
  "pl_bmasse",
  "st_rad",
  "st_teff",
  "sy_jmag",
  "pl_eqt"
)

sapply(planet_data[tsm_columns], function(x) {
  sum(!is.na(x))
})

sapply(planet_data[tsm_columns], function(x) {
  mean(is.na(x)) * 100
})

sum(!is.na(planet_data$pl_trandep))

sum(!is.na(planet_data$pl_trandur))

sum(!is.na(planet_data$sy_jmag))

grep(
  "tran",
  schema$column_name,
  value = TRUE,
  ignore.case = TRUE
)

tsm_required <- c(
  "pl_rade",
  "pl_bmasse",
  "st_rad",
  "pl_eqt",
  "sy_jmag"
)

sum(complete.cases(planet_data[tsm_required]))


grep(
  "tran",
  schema$column_name,
  value = TRUE,
  ignore.case = TRUE
)

sapply(planet_data[tsm_required], function(x) {
  sum(x <= 0, na.rm = TRUE)
})



schema[schema$column_name == "tran_flag", ]

flag_query <- "
SELECT tran_flag, COUNT(*) AS n
FROM pscomppars
GROUP BY tran_flag
"

flag_url <- paste0(
  base_url,
  "?query=",
  URLencode(flag_query, reserved = TRUE),
  "&format=csv"
)

flag_summary <- read.csv(flag_url)

flag_summary


flag_query <- "
SELECT pl_name, tran_flag
FROM pscomppars
"

flag_url <- paste0(
  base_url,
  "?query=",
  URLencode(flag_query, reserved = TRUE),
  "&format=csv"
)

flag_data <- read.csv(flag_url)

sum(duplicated(flag_data$pl_name))

planet_data <- merge(
  planet_data,
  flag_data,
  by = "pl_name",
  all.x = TRUE,
  sort = FALSE
)

dim(planet_data)
table(planet_data$tran_flag, useNA = "ifany")

planet_data <- merge(
  planet_data,
  flag_data,
  by = "pl_name",
  all.x = TRUE,
  sort = FALSE
)

dim(planet_data)
table(planet_data$tran_flag, useNA = "ifany")

# Confirmed transiting planets
transiting_planets <- planet_data[
  planet_data$tran_flag == 1,
]

nrow(transiting_planets)

# Transiting planets with all required TSM measurements
tsm_candidates <- transiting_planets[
  complete.cases(transiting_planets[tsm_required]),
]

nrow(tsm_candidates)

table(planet_data$tran_flag)


grep(
  "tran_flag",
  colnames(planet_data),
  value = TRUE
)

table(planet_data$tran_flag.x, useNA = "ifany")

table(planet_data$tran_flag.y, useNA = "ifany")

planet_data$tran_flag <- planet_data$tran_flag.y

planet_data$tran_flag.x <- NULL
planet_data$tran_flag.y <- NULL

dim(planet_data)

table(planet_data$tran_flag, useNA = "ifany")

transiting_planets <- planet_data[
  planet_data$tran_flag == 1,
]

tsm_candidates <- transiting_planets[
  complete.cases(transiting_planets[tsm_required]),
]

nrow(transiting_planets)
nrow(tsm_candidates)

grep(
  "tsm",
  schema$column_name,
  value = TRUE,
  ignore.case = TRUE
)


tsm_query <- "
SELECT pl_name, pl_tsm, pl_tsmerr1, pl_tsmerr2, pl_tsmlim
FROM pscomppars
"

tsm_url <- paste0(
  base_url,
  "?query=",
  URLencode(tsm_query, reserved = TRUE),
  "&format=csv"
)

nasa_tsm <- read.csv(
  tsm_url,
  stringsAsFactors = FALSE
)

dim(nasa_tsm)

head(nasa_tsm)

sum(!is.na(nasa_tsm$pl_tsm))

summary(nasa_tsm$pl_tsm)

sum(duplicated(nasa_tsm$pl_name))

planet_data <- merge(
  planet_data,
  nasa_tsm,
  by = "pl_name",
  all.x = TRUE,
  sort = FALSE
)

dim(planet_data)

sum(!is.na(planet_data$pl_tsm))



sum(planet_data$pl_tsm == 0, na.rm = TRUE)

# Inspect zero-TSM planets
planet_data[
  !is.na(planet_data$pl_tsm) &
    planet_data$pl_tsm == 0,
  c("pl_name", "pl_rade", "pl_bmasse",
    "st_rad", "pl_eqt", "sy_jmag", "pl_tsm")
]

table(planet_data$pl_tsmlim, useNA = "ifany")

tsm_candidates <- planet_data[
  planet_data$tran_flag == 1 &
    complete.cases(planet_data[tsm_required]),
]


tsm_candidates$scale_factor <- ifelse(
  tsm_candidates$pl_rade < 1.5, 0.19,
  ifelse(
    tsm_candidates$pl_rade < 2.75, 1.26,
    ifelse(
      tsm_candidates$pl_rade < 4.0, 1.28,
      1.15
    )
  )
)

tsm_candidates$calculated_tsm <-
  tsm_candidates$scale_factor *
  (
    tsm_candidates$pl_rade^3 *
      tsm_candidates$pl_eqt
  ) /
  (
    tsm_candidates$pl_bmasse *
      tsm_candidates$st_rad^2
  ) *
  10^(-tsm_candidates$sy_jmag / 5)


comparison$abs_difference <- abs(comparison$difference)

summary(comparison$abs_difference)

c(
  exact = sum(comparison$abs_difference == 0),
  within_0.1 = sum(comparison$abs_difference <= 0.1),
  within_0.5 = sum(comparison$abs_difference <= 0.5),
  within_1 = sum(comparison$abs_difference <= 1)
)

comparison[
  order(-comparison$abs_difference),
  c("planet", "calculated", "nasa", "difference")
][1:15, ]


problem_planets <- c(
  "Kepler-446 b",
  "K2-268 b",
  "K2-141 c",
  "Kepler-1005 b",
  "Kepler-273 b"
)

tsm_candidates[
  tsm_candidates$pl_name %in% problem_planets,
  c(
    "pl_name",
    "pl_rade",
    "pl_bmasse",
    "st_rad",
    "pl_eqt",
    "sy_jmag",
    "scale_factor",
    "calculated_tsm",
    "pl_tsm"
  )
]

table(
  cut(
    tsm_candidates$pl_rade,
    breaks = c(-Inf, 1.5, 2.75, 4, Inf),
    right = FALSE
  )
)

tsm_candidates$scale_factor <- ifelse(
  tsm_candidates$pl_rade <= 1.5, 0.19,
  ifelse(
    tsm_candidates$pl_rade <= 2.75, 1.26,
    ifelse(
      tsm_candidates$pl_rade < 4.0, 1.28,
      1.15
    )
  )
)

tsm_candidates$calculated_tsm <-
  tsm_candidates$scale_factor *
  (
    tsm_candidates$pl_rade^3 *
      tsm_candidates$pl_eqt
  ) /
  (
    tsm_candidates$pl_bmasse *
      tsm_candidates$st_rad^2
  ) *
  10^(-tsm_candidates$sy_jmag / 5)

tsm_candidates$calculated_tsm_rounded <-
  round(tsm_candidates$calculated_tsm, 1)

comparison <- data.frame(
  planet = tsm_candidates$pl_name,
  calculated = tsm_candidates$calculated_tsm_rounded,
  nasa = tsm_candidates$pl_tsm
)

comparison$difference <- comparison$calculated - comparison$nasa

comparison$abs_difference <- abs(comparison$difference)

summary(comparison$abs_difference)

c(
  exact = sum(comparison$abs_difference == 0),
  within_0.1 = sum(comparison$abs_difference <= 0.1),
  within_0.5 = sum(comparison$abs_difference <= 0.5),
  within_1 = sum(comparison$abs_difference <= 1)
)

comparison %>%
  arrange(desc(abs_difference)) %>%
  head(10)

remaining_planets <- c(
  "K2-141 c",
  "Kepler-547 b",
  "Kepler-462 c"
)

tsm_candidates[
  tsm_candidates$pl_name %in% remaining_planets,
  c(
    "pl_name",
    "pl_rade",
    "pl_bmasse",
    "st_rad",
    "pl_eqt",
    "sy_jmag",
    "scale_factor",
    "calculated_tsm",
    "pl_tsm"
  )
]

tsm_candidates[
  tsm_candidates$pl_name %in% remaining_planets,
  c(
    "pl_name",
    "pl_radeerr1",
    "pl_radeerr2",
    "pl_bmasseerr1",
    "pl_bmasseerr2",
    "st_raderr1",
    "st_raderr2"
  )
]

query <- "
SELECT
    pl_name,
    pl_rade,
    pl_rade_reflink,
    pl_bmasse,
    pl_bmasse_reflink,
    pl_eqt,
    pl_eqt_reflink,
    st_rad,
    st_rad_reflink,
    sy_jmag,
    sy_jmag_reflink,
    pl_tsm
FROM pscomppars
WHERE pl_name IN (
    'K2-141 c',
    'Kepler-547 b',
    'Kepler-462 c'
)
"

url <- paste0(
  base_url,
  "?query=",
  URLencode(query, reserved = TRUE),
  "&format=csv"
)

reference_data <- read.csv(url)

print(reference_data)

write.csv(
  tsm_candidates,
  "../data/processed/tsm_validated_candidates.csv",
  row.names = FALSE
)

write.csv(
  comparison,
  "../data/processed/tsm_nasa_validation.csv",
  row.names = FALSE
)

environmental_features <- c(
  "st_teff",
  "st_lum",
  "st_met",
  "pl_orbeccen",
  "pl_orbper",
  "pl_orbsmax",
  "sy_snum",
  "sy_pnum"
)

data.frame(
  feature = environmental_features,
  available = environmental_features %in% names(planet_data),
  missing = sapply(
    planet_data[environmental_features],
    function(x) sum(is.na(x))
  ),
  missing_percentage = sapply(
    planet_data[environmental_features],
    function(x) mean(is.na(x)) * 100
  )
)


environmental_numeric <- c(
  "st_teff",
  "st_lum",
  "st_met",
  "pl_orbeccen",
  "pl_orbper",
  "pl_orbsmax"
)

correlation_matrix <- cor(
  planet_data[environmental_numeric],
  use = "pairwise.complete.obs"
)

round(correlation_matrix, 2)

cor(
  planet_data$pl_orbper,
  planet_data$pl_orbsmax,
  use = "complete.obs"
)

sum(
  complete.cases(
    planet_data[, c("pl_orbper", "pl_orbsmax")]
  )
)


# Check whether NASA and PHL datasets share planet names
sum(
  planet_data$pl_name %in% data$pl_name
)

# Check PHL classification distribution
table(data$p_habitable)

# Check class proportions
prop.table(table(data$p_habitable)) * 100


# Inspect NASA planet names
head(planet_data$pl_name, 20)

# Inspect PHL planet names
head(data$pl_name, 20)

# Remove spaces and hyphens for a preliminary comparison
nasa_names <- tolower(gsub("[ -]", "", planet_data$pl_name))
phl_names <- tolower(gsub("[ -]", "", data$pl_name))

sum(nasa_names %in% phl_names)

# Display all PHL column names
names(data)

# Find columns that might contain planet names
grep(
  "name|planet|host",
  names(data),
  value = TRUE,
  ignore.case = TRUE
)
head(data$CORRECT_COLUMN_NAME, 20)


head(data$p_name, 20)
head(data$p_name_kepler, 20)
head

sum(planet_data$pl_name %in% data$p_name)

nasa_names <- tolower(
  gsub("[ -]", "", planet_data$pl_name)
)

phl_names <- tolower(
  gsub("[ -]", "", data$p_name)
)

sum(nasa_names %in% phl_names)

phl_kepler <- tolower(
  gsub("[ -]", "", data$p_name_kepler)
)

phl_koi <- tolower(
  gsub("[ -]", "", data$p_name_koi)
)

sum(nasa_names %in% phl_kepler)
sum(nasa_names %in% phl_koi)

# Create normalized names
nasa_key <- tolower(gsub("[ -]", "", planet_data$pl_name))
phl_key  <- tolower(gsub("[ -]", "", data$p_name))

# Check duplicate normalized PHL names
sum(duplicated(phl_key))

# Check missing or empty names
sum(is.na(phl_key) | phl_key == "")

exact_match <- planet_data$pl_name %in% data$p_name

normalized_match <- nasa_key %in% phl_key

extra_matches <- which(normalized_match & !exact_match)

# Inspect the additional matches
data.frame(
  nasa_name = planet_data$pl_name[extra_matches],
  phl_name = data$p_name[
    match(nasa_key[extra_matches], phl_key)
  ]
)


# Find corresponding PHL rows for NASA planets
phl_index <- match(nasa_key, phl_key)

# Keep only successfully matched NASA planets
matched_rows <- which(!is.na(phl_index))

# Extract corresponding datasets
nasa_matched <- planet_data[matched_rows, ]

phl_matched <- data[phl_index[matched_rows], ]

# Check classification distribution
table(phl_matched$p_habitable)

# Check percentages
prop.table(table(phl_matched$p_habitable)) * 100

# Check whether normalized PHL names are unique
sum(duplicated(phl_key))

# Check whether normalized NASA names are unique
sum(duplicated(nasa_key))


phl_duplicates <- phl_key[
  duplicated(phl_key) |
    duplicated(phl_key, fromLast = TRUE)
]

data.frame(
  normalized_name = phl_duplicates,
  original_name = data$p_name[
    phl_key %in% phl_duplicates
  ]
)

# Add PHL classification to NASA matched records
model_data <- nasa_matched

model_data$p_habitable <- phl_matched$p_habitable

# Verify dimensions
dim(model_data)

# Verify target distribution
table(model_data$p_habitable)

# Check host-star distribution
length(unique(model_data$hostname))

y <- model_data$p_habitable


# Add PHL classification to NASA matched records
model_data <- nasa_matched

model_data$p_habitable <- phl_matched$p_habitable

# Verify dimensions
dim(model_data)

# Verify target distribution
table(model_data$p_habitable)

# Check host-star distribution
length(unique(model_data$hostname))

y <- model_data$p_habitable


# Check missing values in selected features
features <- c(
  "pl_rade",
  "pl_bmasse",
  "pl_dens",
  "pl_eqt",
  "pl_insol",
  "pl_orbsmax",
  "pl_orbeccen",
  "st_teff",
  "st_lum",
  "st_met",
  "st_mass",
  "st_age"
)

colSums(is.na(model_data[features]))

# Count complete cases
complete_rows <- complete.cases(model_data[features])

table(model_data$p_habitable[complete_rows])


# Missing values among positive examples
positive_data <- model_data[
  model_data$p_habitable == 1,
]

colSums(is.na(positive_data[features]))

# Number of missing features per planet
model_data$missing_count <- rowSums(
  is.na(model_data[features])
)

# Compare missingness by target class
aggregate(
  missing_count ~ p_habitable,
  data = model_data,
  FUN = function(x) {
    c(
      mean = mean(x),
      median = median(x),
      maximum = max(x)
    )
  }
)

features <- c(
  "pl_rade",
  "pl_bmasse",
  "pl_dens",
  "pl_eqt",
  "pl_insol",
  "pl_orbsmax",
  "pl_orbeccen",
  "st_teff",
  "st_lum",
  "st_met",
  "st_mass",
  "st_age"
)

target <- "p_habitable"


# Number of distinct host stars containing positive planets
length(unique(
  model_data$hostname[
    model_data$p_habitable == 1
  ]
))


model_data_final <- model_data[
  ,
  c("hostname", "p_habitable", features)
]

write.csv(
  model_data_final,
  "../data/processed/exoplanet_model_dataset.csv",
  row.names = FALSE
)