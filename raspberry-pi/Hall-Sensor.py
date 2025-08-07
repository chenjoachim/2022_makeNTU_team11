import time,datetime,sys
import RPi.GPIO as GPIO
import requests
import json

preurl = "http://10.10.2.88:3000/door/335"
headers = {'Content-type': 'application/json', 'Accept':'text/plain'}

sense_pin = 24 #接霍爾感測器
#LED_pin = 36    #接LED(這應該不用)
RPM = 0         #這實驗是在馬達黏一個磁鐵，用霍爾感測器測轉速(應該也用不到)

GPIO.setmode(GPIO.BCM)
GPIO.setup(sense_pin,GPIO.IN)
#GPIO.setup(LED_pin,GPIO.OUT)
last_time = time.time()
this_time = time.time()
i=0
last_data = 0

def Event(channel):
    global i, sense_pin, preurl, headers, last_data
    #GPIO.output(LED_pin,True)
    #this_time = time.time()
    #RPM = (60/(this_time - last_time))
    #print('current RPM = ' , '{:7.1f}'.format(RPM))
    time.sleep(0.5)
    if(last_data == GPIO.input(sense_pin)):
        pass
    elif(GPIO.input(sense_pin) == 0):
        print('Door closed', i)
        data = {"door": "close"}
        r = requests.patch(preurl, data = json.dumps(data), headers = headers)
        print(r.text)
        last_data = 0
    else:
        print('Door opened', i)
        data = {"door": "open"}
        r = requests.patch(preurl, data = json.dumps(data), headers = headers)
        print(r.text)
        last_data = 1
    
    #last_time = this_time
    #GPIO.output(LED_pin,False)
    return()


GPIO.add_event_detect(sense_pin, GPIO.BOTH, callback = Event, bouncetime = 1000)
#bouncetime = 1代表rising_edge完隔1毫秒再進event，如果測試有false output要再設長一點

try:
    while True:
        time.sleep(0.5)     #一直等待事件發生，我們原本運行的函式可以寫這邊
        print(GPIO.input(sense_pin))
except:
    time.sleep(2)
    #GPIO.output(LED_pin,False)
    GPIO.remove_event_detect(sense_pin) #偵測模式關閉
    GPIO.cleanup()
    print('Done')