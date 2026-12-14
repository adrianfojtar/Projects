from hailo_platform import VDevice 
print("Sprawdzamy akcelerator Hailo...") 
devices = VDevice.scan() 
if len(devices) == 0: 
    print("Hailo nie wykryte w systemie!") 
else: 
    print("Hailo :", devices) 
    print("Accelerator Hailo dostepny!") 