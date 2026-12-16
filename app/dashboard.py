"""Presentation of reported device values; no guessed specifications."""
import math
def number(value):return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0
def text(value):
 if value is None or value=='':return 'Not reported'
 if isinstance(value,bool):return 'Yes' if value else 'No'
 return str(value)
def size(value):return f'{value/1024**3:.1f} GiB' if number(value) else 'Not reported'
def overview(data):
 info=data.get('Device',{});battery=data.get('Battery',{}).get('Summary',{});storage=data.get('Storage',{})
 total=storage.get('TotalDataCapacity');free=storage.get('TotalDataAvailable');valid=number(total) and total>0 and number(free) and free<=total
 charge=battery.get('Charge (%)');charge=charge if number(charge) and charge<=100 else None
 fields={
 'Product type':text(info.get('ProductType')),'Hardware model':text(info.get('HardwareModel')),'Model number':text(info.get('ModelNumber')),
 'Serial number':text(info.get('SerialNumber')),'Chip ID':text(info.get('ChipID')),'Device color':text(info.get('DeviceColor')),
 'iOS version':text(info.get('ProductVersion')),'Build number':text(info.get('BuildVersion')),'Activation':text(info.get('ActivationState')),
 'Device class':text(info.get('DeviceClass')),'Region':text(info.get('RegionInfo')),'Time zone':text(info.get('TimeZone')),
 'Battery charge':f'{charge:g}%' if charge is not None else 'Not reported','Charging':text(battery.get('Charging')),
 'Charge cycles':text(battery.get('Cycle count')),'Design capacity':text(battery.get('Design capacity (mAh)')),
 'Full-charge capacity':text(battery.get('Full-charge capacity (mAh)')),'Capacity ratio':text(battery.get('Calculated capacity ratio (%)')),
 'Data capacity':size(total),'Used data':size(total-free) if valid else 'Not reported','Free data':size(free),
 'Wi-Fi address':text(info.get('WiFiAddress')),'Bluetooth address':text(info.get('BluetoothAddress')),'Baseband version':text(info.get('BasebandVersion'))}
 if fields['Design capacity']!='Not reported':fields['Design capacity']+=' mAh'
 if fields['Full-charge capacity']!='Not reported':fields['Full-charge capacity']+=' mAh'
 if fields['Capacity ratio']!='Not reported':fields['Capacity ratio']+='% (calculated)'
 return fields,charge,round((total-free)/total*100) if valid else None
