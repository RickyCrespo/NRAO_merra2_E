# MERRA-2 Analysis
This code automatically downloads data from the MERRA-2 database and produces graphs of the average diurnal cycle by month and the average daily value for the desired data product. The graphs also display errorbars of the standard deviation of the calculated values.

# `merra.py` file 
## `MERRA()` class
The `MERRA()` class includes all the main functions to analyze the MERRA-2 data. To initialize an object, do `location = MERRA(field_id, coords, name)`. The `field_id` variable passes all the data products that will be downloaded from the database. Some examples are T2M (temperature at 2 meters) and TQV (total precipitable water vapor). The `coords` variable passes a tuple which defines the coordinates for the desired location. Finally, the `name` variable specifies the name that will be included in the title of the graphs. This variable is optional if using the `get_all_graphs()` function in `main.py`.

### The `MERRA()` class includes the following functions:
#### Instance methods:

| Function                                                   | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `get_diurnal_cycle(years, months, remove_outliers = True)` | - Creates the graphs for the monthly diurnal cycles.<br>- `years` passes the year range for which the data will be downloaded.<br>- `months` passes the month range for which the data will be downloaded<br>- `months` is set to all twelve months of the years by default. If a specific list of months is desired, use the `months()` enum class in `MERRA()`.<br>-  `remove_outliers` removes any value outside the specified WMO code. Default values are 0-3. This can be changed within the `__init__` function in `MERRA()`. |
| `get_daily_stats(years, months, remove_outliers = True)`   | - Creates the graphs for the daily average values.<br>- `years` and `months` and `remove_outliers` is same as in the `get_diurnal_cycle()` function.                                                                                                                                                                                                                                                                                                                                                                                 |

#### Static methods:

| Function                              | Description                                                                                 |
| ------------------------------------- | ------------------------------------------------------------------------------------------- |
| `set_credentials(username, password)` | - Sets the username and password to access the MERRA-2 database.                            |
| `get_credentials()`                   | - Returns the username and password.                                                        |
| `debug(debug = True)`                 | - Prevents deleting downloaded files.<br>- Will only download if `temp` directory is empty. |

#### Properties:

| Property   | Description                                                                                        |
| ---------- | -------------------------------------------------------------------------------------------------- |
| `obj.name` | - Sets name of the desired object.<br>- Necesarry if name has not been defined in the constructor. |
## `month()` enum
The `month()` enum class is used to define the list of desired months for which to download the data. You can define a month by doing `m = month.JAN`. The enum class includes `m.name`, which returns the title of the month, and `m.value`, which returns the numerical value for the month in string format.

# `main.py`
The `main.py` file is where the main objects are initialized. This file also includes the `get_all_graphs()` function, which automatically detects the `MERRA()` class objects in the file and performs the `get_diurnal_cycles()` and `get_daily_stats()` functions for all months of the years.

# Disclaimor
This code includes scripts from the following GitHub repository: https://github.com/emilylaiken/merradownload. The scripts were used to download the MERRA-2 data. Changes have been made to validate the downloaded files. Aditionally, WMO codes where download from the Open-Meteo database (https://open-meteo.com/en/docs/gfs-api?hourly=weather_code). 

# Required Dependencies
- pip install openmeteo-requests
- pip install requests-cache retry-requests numpy pandas
- pip install xarray
- pip install python-dateutil