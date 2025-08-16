import scrape.merra_scraping as download
import os
import subprocess
import numpy as np
import xarray as xr
import matplotlib.pyplot as plt
import math
from enum import Enum
import csv
import datetime
from meteo_fetch import fetch
import calendar

class month(Enum):
    JAN = 1
    FEB = 2
    MAR = 3
    APR = 4
    MAY = 5
    JUN = 6
    JUL = 7
    AUG = 8
    SPT = 9
    OCT = 10
    NOV = 11
    DEC = 12

class MERRA():
    username = ''
    password = ''

    def __init__(self, dataset, coords, name='rand'):
        self.__dataset = dataset
        self.__field_id = []
        for _, _, field in dataset:
            for f in field:
                self.__field_id.append(f)
        self.__name = str(name)
        self.__coords = [coords]; self.__coords = [(self.__name, lat, lon) for lat, lon in self.__coords]
        self.__all_months = False
        self.__rm_outliers = True

        # WMO code 4501
        MERRA.WMO_codes = [0,1,2]
    
    @staticmethod
    def set_credentials(username, password):
        MERRA.username = username
        MERRA.password = password

        # Necessary variables
        MERRA.__git_root = subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip()
        MERRA.folder_contents = [f for f in os.listdir(f'{MERRA.__git_root}/temp/') if not f.startswith('.')]
        MERRA.folder_is_empty = len(MERRA.folder_contents) == 0
        MERRA.__debug = False

    @staticmethod
    def get_credentials():
        return MERRA.username, MERRA.password
    
    @staticmethod
    def debug(debug = True):
        MERRA.__debug = debug
    
    @property
    def name(self):
        return self.__name
    
    @name.setter
    def name(self, name):
        self.__name = str(name)
        self.__coords = [(self.__name, lat, lon) for _, lat, lon in self.__coords]

    def __set_folder(self, field):
        download_path = os.path.join('Results', field, self.name)
        if not os.path.exists(download_path):
            os.makedirs(download_path)

    def __get_dir_list(self, loc):
        files = []
        temp = []
        for i in range(len(self.__field_id)):
            field = f'{MERRA.__git_root}/temp/{self.__field_id[i]}/{loc}'
            for item in os.listdir(field):
                temp.append(os.path.join(field, item))
            files.append(np.array(temp))
            temp.clear()
        return files
    
    def __set_datasets(self, months = [m for m in month]):

        # Set dict
        values_day = {}
        values_month = {}
        values_month_day = {}

        for field in self.__field_id:
            values_day[field] = {}
            values_month[field] = {}
            values_month_day[field] = {}

            for d in range(1,367):
                values_day[field][f"{d:03d}"] = {}

            for m in months:
                m = f"{m.value:02d}"
                values_month[field][m] = {}
                values_month_day[field][m] = {}
                values_month[field][m]['values'] = []

                for d in range(1, 32):
                    d = f"{d:02d}"
                    values_month_day[field][m][d] = {}
                    values_month_day[field][m][d]['values'] = []

        for field in self.dirs:
            for file_path in field:
                ds = xr.open_dataset(file_path, engine="netcdf4")
                variable = list(ds.keys())[0]
                valid = True
                
                values = ds[variable].values
                ds.close()
                
                filename = os.path.basename(file_path)
                parts = filename.split('.')

                try:
                    date_str = parts[-2]  # Get '20240901' for example
                    if len(date_str) != 8 or not date_str.isdigit():
                        raise ValueError
                    month = date_str[4:6]
                    day = date_str[6:8]
                except (IndexError, ValueError):
                    raise ValueError(f"Unexpected filename format: {filename}")
                
                if self.__rm_outliers:
                    day_dt = np.full(24, np.nan)
                    for h in range(0, 24):
                        WMO = int(self.WMO_dict[date_str][h])
                        if WMO not in MERRA.WMO_codes:
                            print(f'WMO: {WMO}, Value: {values[h, 0, 0]}, Date: {date_str}, Hour: {h}')
                            continue
                        day_dt[h] = values[h, 0, 0]
                else:
                    day_dt = values[:, 0, 0]
            
                values_month[variable][month]['values'].append(day_dt)
                values_month_day[variable][month][day]['values'].append(day_dt)

                # Units
                values_month[variable]['units'] = ds[variable].units
                values_month_day[variable]['units'] = ds[variable].units    
        
        # To numpy
        for field in self.__field_id:
            for m in months:
                m = f"{m.value:02d}"
                values_month[field][m]['values'] = np.array(values_month[field][m]['values'])
                for d in range(1, 32):
                    d = f"{d:02d}"
                    values_month_day[field][m][d]['values'] = np.array(values_month_day[field][m][d]['values'])

        if MERRA.__debug == False:
            download.delete_data(self.__field_id)

        return values_day, values_month, values_month_day

    def get_diurnal_cycle(self, years, months = [m for m in month], remove_outliers = True):

        self.__rm_outliers = remove_outliers

        if len(months) == 12:
            self.__all_months = True

        loc = self.name
        if MERRA.folder_is_empty or (not MERRA.__debug and MERRA.folder_contents):
            download.dowload_data(
                self.username, 
                self.password, 
                years,
                months, 
                self.__dataset,
                self.__coords
            )
        self.dirs = self.__get_dir_list(loc)
        if self.__rm_outliers == True:
            self.WMO_dict = fetch(self.__coords[0], years)
        self.data_day, self.data_month, self.data_month_day = self.__set_datasets(months)

        # Calculate figure size
        max_cols = 4
        n_months = len(months)
        n_cols = min(n_months, max_cols)
        n_rows = math.ceil(n_months / max_cols)

        # Average and Standard Deviation by hour calculation
        hours = np.arange(24)
        for field in self.__field_id:
            fig, axes = plt.subplots(n_rows, n_cols, figsize=(4 * n_cols, 3 * n_rows))
            axes = axes.flatten() if n_months > 1 else [axes]
            for i, m in enumerate(months):
                title = m.name
                m = f"{m.value:02d}"
                ax = axes[i]

                avg = np.nanmean(self.data_month[field][m]['values'], axis=0)
                std = np.nanstd(self.data_month[field][m]['values'], axis=0)
                self.data_month[field][m]['avg'] = avg
                self.data_month[field][m]['std'] = std

                ax.errorbar(hours, avg, std, fmt='o', capsize=4)
                ax.set_title(f'{title}')
            
            self.__set_folder(field)
            filename = f'Results/{field}/{loc}/Avg_{field}_{loc}_{months[0].name}-{months[-1].name}_{years[0]}-{years[-1]}'
            fig.tight_layout(pad=4.5)
            fig.suptitle(f'Average {field} at {loc} ({months[0].name}-{months[-1].name}, {years[0]} - {years[-1]})', fontsize=18)
            fig.supxlabel('Hour', fontsize=14)
            fig.supylabel(self.data_month[field]['units'], fontsize=14)
            plt.savefig(f'{filename}.jpg', dpi = 300)
            plt.clf()

        self.__write_csv(months, years, types=['monthly'])

    def get_daily_stats(self, years, months = [m for m in month], remove_outliers = True):

        self.__rm_outliers = remove_outliers

        loc = self.name
        if (not self.__all_months) and (not MERRA.__debug or MERRA.folder_is_empty):
            download.dowload_data(
                self.username, 
                self.password, 
                years,
                months, 
                self.__dataset,
                self.__coords
            )
            self.dirs = self.__get_dir_list(loc)
            if self.__rm_outliers == True:
                self.WMO_dict = fetch(self.__coords[0], years)
            self.data_day, self.data_month, self.data_month_day = self.__set_datasets(months)
        else:
            print('Data has already been downloaded...')

        leap_year = next((y for y in years if calendar.isleap(y)), years[0])
        for field in self.__field_id:
            day_indices, d_count = [], 1
            avg_t = []
            std_t = []
            
            for m in months:
                m_int = m.value
                m_str = f"{m_int:02d}"
                for d in range(1, 32):
                    try:
                        datetime.date(leap_year, m_int, d)
                    except ValueError:
                        continue 

                    d_str = f"{d:02d}"
                    avg = []
                    std = []
                    try:
                        day_data = self.data_month_day[field][m_str][d_str]['values']
                        if len(day_data) > 0:
                            day_data = np.array(day_data)

                            avg = np.nanmean(day_data)
                            std = np.nanstd(day_data)
                            avg_t.append(np.nanmean(day_data))
                            std_t.append(np.nanstd(day_data))
                            day_indices.append(d_count)

                            self.data_month_day[field][m_str][d_str]['avg'] = np.array(avg)
                            self.data_month_day[field][m_str][d_str]['std'] = np.array(std)
                            
                            self.data_day[field][f"{d_count:03d}"]['avg'] = np.array(avg)
                            self.data_day[field][f"{d_count:03d}"]['std'] = np.array(std)
                    except KeyError:
                        pass
                    d_count += 1
        
            self.__set_folder(field)
            filename = f'Results/{field}/{loc}/Avg_{field}_{loc}_{years[0]}-{years[-1]}'
            plt.title(f'Average {field} at {loc} ({years[0]} - {years[-1]})', fontsize=18)
            plt.xlabel('Day', fontsize=14)
            plt.ylabel(self.data_month[field]['units'], fontsize=14)
            plt.plot(day_indices, avg_t)
            plt.fill_between(day_indices, y1 = np.subtract(avg_t, std_t), y2 = np.add(avg_t, std_t), color='blue', alpha=0.2, label='Error Region')
            plt.savefig(f'{filename}.jpg', dpi = 300)
            plt.clf()

        self.__write_csv(months, years, types=['daily-monthly', 'daily'])

    def __write_csv(self, months, years, types):

        for type in types:  
            # Monthly CSV
            match type:
                case 'monthly':
                    data = self.data_month
                    title = ['Monthly Diurnal Cycle']
                case 'daily':
                    data = self.data_day
                    title = ['Daily Data']
                case 'daily-monthly':
                    data = self.data_month_day
                    title = ['Yearly Data by Month and Day']
            
            for field in self.__field_id:
                filename = f'Avg_{type}_{field}_{self.name}_{years[0]}-{years[-1]}'

                with open(f'Results/{field}/{self.name}/{filename}.csv', 'w', newline='') as csvfile:
                    csv_writer = csv.writer(csvfile)

                    # Metadata heather
                    csv_writer.writerow(title)
                    csv_writer.writerow(['----------------------------'])
                    csv_writer.writerow(['Years: ', f'{years[0]} - {years[-1]}'])
                    csv_writer.writerow(['Months: ', f'{months[0].name} - {months[-1].name}'])
                    csv_writer.writerow(['Generated with MERRA-2 data'])
                    
                    csv_writer.writerow([])
                    csv_writer.writerow(['----------------------------'])
                    csv_writer.writerow(['Field: ', f'{field}'])
                    csv_writer.writerow(['----------------------------'])
                    heather = ['avg', 'std']

                    match type:
                        case 'monthly':
                            for m in months:
                                csv_writer.writerow([])
                                csv_writer.writerow([f'Month:', m.name])
                                csv_writer.writerow(heather)
                                m = f"{m.value:02d}"

                                for i in range(24):
                                    avg = data[field][m]['avg'][i]
                                    std = data[field][m]['std'][i]
                                    csv_writer.writerow([avg, std])

                        case 'daily':
                            csv_writer.writerow([])
                            csv_writer.writerow(heather)

                            for d in range(1, 367):
                                d = f"{d:03d}"
                                try:
                                    if len(data[field]) > 0:
                                        avg = data[field][d]['avg']
                                        std = data[field][d]['std']
                                        csv_writer.writerow([avg, std])
                                except KeyError:
                                    pass
                        
                        case 'daily-monthly':
                            for m in months:
                                csv_writer.writerow([])
                                csv_writer.writerow([f'Month:', m.name])
                                csv_writer.writerow(heather)
                                m = f"{m.value:02d}"

                                for d in range(1,32):
                                    d = f"{d:02d}"
                                    try:
                                        if len(data[field]) > 0:
                                            avg = data[field][m][d]['avg']
                                            std = data[field][m][d]['std']
                                            csv_writer.writerow([avg, std])
                                    except KeyError:
                                        pass
