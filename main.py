from merra import MERRA
from merra import month

#######################
###### Functions ######
#######################
def get_all_graphs():
    for name, value in list(globals().items()):
        if not name.startswith('__') and isinstance(value, MERRA):
            value.name = name
            value.get_diurnal_cycle(years, remove_outliers=False)
            value.get_daily_stats(years, remove_outliers=False)

#######################
##### Credentials #####
#######################
username = 'YOUR_USERNAME'
password = 'YOUR_PASSWORD'
MERRA.set_credentials(username, password)

#######################
###### Locations ######
#######################
dataset = [
    [
        'M2I1NXASM',
        'inst1_2d_asm_Nx',
        [
            'T2M',
            'TQV',
            'TQL'
        ],
    ],
        [
        'M2T1NXRAD',
        'tavg1_2d_rad_Nx',
        ['CLDTOT']
    ]
]
# years = [y for y in range(2010,2025)]
years = [2021, 2022]

VLA = MERRA(
    dataset=dataset,
    coords = (34.0787492, -107.6177275),
)
'''
Arecibo = MERRA(
    field_id=field_id,
    coords = (18.3443, -66.757),
)

Green_Bank = MERRA(
    field_id=field_id,
    coords = (38.4314, -79.8192),
)
'''
#######################
###### Commands #######
#######################
# MERRA.debug()
get_all_graphs()

'''
Example code of how to manually run methods for each individual object 
and define the month range.

months = [month.JAN, month.JUL]
VLA = MERRA(
    field_id=field_id,
    coords = (34.0787492, -107.6177275),
    name = 'VLA'
)
VLA.get_diurnal_cycle(years, months)
VLA.get_daily_stats(years, months)
'''