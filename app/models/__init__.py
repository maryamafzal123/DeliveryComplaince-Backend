# Centralized models package
# Import all models here when they are created
# Example:
# from .user import User
# from .vehicle import Vehicle
# from .unit import Unit
from .base import BaseModel
from .user import User
from .vehicle import Vehicle
from .group_type import GroupType
from .unit import Unit
from .delivery import Delivery, DeliveryCronjob, DeliveryStop, CsvImportDelivery
from .dispatch import Dispatch, DispatchCron, CsvImportDispatch
from .cronPTW import CronPTW
from .cronTR import CronTR
from .obd import Obd
from .traccar_vehicle_geofence import TraccarVehicleGeofence
from .stop_cron import StopCron
from .stopage_cron import StopageCron
from .vehicle_stopage import VehicleStopage

