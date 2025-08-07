import serial
import LCD1602
import time
import requests
import json
import os
import datetime,sys
import RPi.GPIO as gpio

#requests settings
preurl = "http://10.10.2.88:3000/"
headers = {'Content-type': 'application/json', 'Accept':'text/plain'}
room = '335'

#Hall sensor settings
sense_pin = 24
gpio.setmode(gpio.BCM)
gpio.setup(sense_pin,gpio.IN)
DOOR_CLOSE = 0
DOOR_OPEN = 1

#Buzzer settings
buzzer = 16
gpio.setup(buzzer, gpio.OUT)

#
CONTROL_PIN = 17
PWM_FREQ = 50
STEP = 15
rotate_degree=[180,0]
gpio.setup(CONTROL_PIN,gpio.OUT)

pwm = gpio.PWM(CONTROL_PIN,PWM_FREQ)
pwm.start(0)

def angle_to_duty_cycle(angle=0):
    duty_cycle = (0.05*PWM_FREQ)+(0.19*PWM_FREQ*angle/180)
    return duty_cycle

def switch2deg(deg):
    dc = angle_to_duty_cycle(deg)
    pwm.ChangeDutyCycle(dc)

def play(strt):
    notes = list([659, 622, 658, 624, 660, 493, 586, 589, 522, 444, 444, 444, 444, 444, 444, 888, 888, 888*2])
    cur = int(time.time())
    t = notes[(cur-strt)%18]
    half_pitch = 1/(2*t)
    for i in range(t):
        gpio.output(buzzer, gpio.HIGH)
        time.sleep(half_pitch)
        gpio.output(buzzer, gpio.LOW)
        time.sleep(half_pitch)

#initializing LCD
LCD1602.init(0x27, 1)   # init(slave address, background light)

LCD1602.clear()
LCD1602.write(0, 0, 'System')
LCD1602.write(0, 1, 'initializing')
time.sleep(5)

LCD1602.clear()
LCD1602.write(0, 0, 'Connecting to')
LCD1602.write(0, 1, 'Database......')

#initializing database
url = preurl + 'door'
prev_door = 0     #use for deciding door open or not
if (gpio.input(sense_pin) == DOOR_CLOSE):
    data = {'room': room, 'door': 'close'}
    prev_door = DOOR_CLOSE
elif (gpio.input(sense_pin) == DOOR_OPEN):
    data = {'room': room, 'door': 'open'}
    prev_door = DOOR_OPEN
print(data)
try:
    r = requests.post(url, data=json.dumps(data), headers=headers, timeout = 3)
except:
    LCD1602.clear()
    LCD1602.write(0, 0, 'DB connection')
    LCD1602.write(0, 1, 'Fail!')
    time.sleep(3)
    LCD1602.clear()
    LCD1602.write(0, 0, 'Connect')
    LCD1602.write(0, 1, 'Technician')
    time.sleep(3)
    LCD1602.clear()
    LCD1602.write(0, 0, 'Error:')
    LCD1602.write(0, 1, 'DB not connected')
    time.sleep(5)
print(r.text)

#initializing NXP
try:
    ser = serial.Serial('/dev/ttyACM0', 9600, timeout=1)
except:
    print("NXP connection failed")
    LCD1602.clear()
    LCD1602.write(0, 0, 'Connect')
    LCD1602.write(0, 1, 'Technician')
    time.sleep(3)
    LCD1602.clear()
    LCD1602.write(0, 0, 'Error:')
    LCD1602.write(0, 1, 'NXP not connected')
    time.sleep(5)
    
#INIT COMPLETE
LCD1602.clear()
LCD1602.write(0, 0, 'INIT')
LCD1602.write(0, 1, 'COMPLETE')
time.sleep(1)

i = 0
allow = False   #allow door to be open
req_time = 0
req_limit = 10
open_time = -1
open_limit = 5
close_time = -1
close_limit = 10

returned = False
noreturn = True

#for print time
prev_time = 0
cmdWorking = False

try:
    while(i < 50):
        #Check if the door is open or not
        print(gpio.input(sense_pin))
        if (prev_door == DOOR_CLOSE and gpio.input(sense_pin) == DOOR_OPEN):
            print("Door opening")
            prev_door = DOOR_OPEN
                
            url = preurl + "door/" + room
            data = {'door': 'open'}
            r = requests.patch(url, data=json.dumps(data), headers=headers)
            print(r.text)
            
            if allow:
                print("This open is allowed")
                open_time = time.time()
                close_time = -1
            else:
                print("Love you")
                LCD1602.clear()
                LCD1602.write(0, 0, 'ILLEGAL')
                LCD1602.write(0, 1, 'OPEN')
                strtime = int(time.time())
                while gpio.input(sense_pin) != DOOR_CLOSE:
                    play(strtime)
                    time.sleep(0.25)
            allow = False
        elif (prev_door == DOOR_OPEN and gpio.input(sense_pin) == DOOR_CLOSE):
            print("Door closing")
            open_time = -1
            close_time = time.time()
            prev_door = DOOR_CLOSE
            noreturn = False
            url = preurl + "door/" + room
            data = {'door': 'close'}
            r = requests.patch(url, data=json.dumps(data), headers=headers)
            print(r.text)
            for i in range(2):
                for deg in rotate_degree:
                    switch2deg(deg)
                    time.sleep(0.8)
                
        #Check if request should be taken away
        if (allow and time.time() - req_time > req_limit):
            url = preurl + "door/" + room
            data = {'door': 'close'}
            r = requests.patch(url, data=json.dumps(data), headers=headers)
            print(r.text)
            LCD1602.clear()
            LCD1602.write(0, 0, 'REQUEST TIME')
            LCD1602.write(0, 1, 'EXCEEDED')
            time.sleep(1)
            allow = False
            returned = False
            
        #Check if open time exceeds the limit.
        elif time.time() - open_time > open_limit and open_time != -1:
            if not returned:
                url = preurl + "door/" + room
                data = {'door': 'overtime'}
                r = requests.patch(url, data=json.dumps(data), headers=headers)
                print(r.text)
                returned = True
            LCD1602.clear()
            LCD1602.write(0, 0, 'OPEN TIME')
            LCD1602.write(0, 1, 'EXCEEDED')
            allow = False
            strtime = int(time.time())
            while gpio.input(sense_pin) != DOOR_CLOSE:
                play(strtime)
                time.sleep(0.25)            
        
        #Check if the person fail to confirm that he/she is back into the room after closing the door.
        elif time.time() - close_time > close_limit and close_time != -1:
            if not noreturn:
                url = preurl + "door/" + room
                data = {'door': 'noreturn'}
                r = requests.patch(url, data=json.dumps(data), headers=headers)
                print(r.text)
                noreturn = True
            
            LCD1602.clear()
            LCD1602.write(0, 0, 'CLOSE TIME')
            LCD1602.write(0, 1, 'EXCEEDED')
            time.sleep(1)
            strtime = int(time.time())
            while gpio.input(sense_pin) != DOOR_CLOSE:
                play(strtime)
                time.sleep(0.25)   
        
        line=str(ser.readline())
        if(len(line)<=4 and not cmdWorking and float(time.time()) - prev_time > 1):   #print time
            LCD1602.clear()
            LCD1602.write(0, 0,"Date: {}".format(time.strftime("%Y/%m/%d")))
            LCD1602.write(0, 1,"Time: {}".format(time.strftime("%H:%M:%S")))
            prev_time = float(time.time())   #update per second
        else:
            code = line[2:-5]
            i = i + 1
            if code!="":
                code = int(code)
                cmdWorking = True
                print(code,i)
            else:
                code=710667
                i = i - 1 #not generated by command
            if(code==2012):#Hello, CM KUAN
                timeout=False
                LCD1602.clear()
                LCD1602.write(0, 0, 'Hello!')
                LCD1602.write(0, 1, 'How may I help?')
                i = i - 1 #Will generate a 0
                    
            elif(code==2):#evaluation
                LCD1602.clear()
                LCD1602.write(0, 0, 'How are you?')
                LCD1602.write(0, 1, '')
            elif(code==4):#Good
                LCD1602.clear()
                LCD1602.write(0, 0, 'Nice!')
                LCD1602.write(0, 1, 'Temperature?')
                symp='false'
            elif(code==5):#Symptoms
                LCD1602.clear()
                LCD1602.write(0, 0, 'Bless you.')
                LCD1602.write(0, 1, 'Temperature?')
                symp='true'
            elif(code<=300 and code>=250):#Temp ??
                degree=(code/10)+10
                LCD1602.clear()
                LCD1602.write(0, 0, 'Temp: '+str(int(degree)))
                LCD1602.write(0, 1, 'Tength place?')
            elif(code<=109 and code>=100):#Temp .?
                degree=float(degree)+float(code%100)/10
                LCD1602.clear()
                LCD1602.write(0, 0, 'Temp: '+str(degree))
                LCD1602.write(0, 1, 'Is this correct?')
            elif(code==1001):#Yes
                LCD1602.clear()
                LCD1602.write(0, 0, str(degree)+' recorded.')
                LCD1602.write(0, 1, 'Request over.')
                url = preurl + 'evaluation'
                print(url)
                data = {'room': room, 'symptom': symp, 'temperature': str(degree)}
                r = requests.post(url, data=json.dumps(data), headers=headers)
                print(r.text)
                time.sleep(2)
                LCD1602.clear()
            elif(code==1002):#No
                LCD1602.clear()
                LCD1602.write(0, 0, 'Ok.')
                LCD1602.write(0, 1, 'Temperature?')
                        
            elif(code==3):#Order
                LCD1602.clear()
                LCD1602.write(0, 0, 'What would')
                LCD1602.write(5, 1, 'you like?')
            elif(code==201):#Pork
                meal = 'pork'
                LCD1602.clear()
                LCD1602.write(0, 0, 'Pork selected.')
                LCD1602.write(0, 1, 'Is this correct?')
            elif(code==202):#Chicken
                meal = 'chicken'
                LCD1602.clear()
                LCD1602.write(0, 0, 'Chicken selected.')
                LCD1602.write(0, 1, 'Is this correct?')
            elif(code==203):#Vegan
                meal = 'vegan'
                LCD1602.clear()
                LCD1602.write(0, 0, 'Vegan selected.')
                LCD1602.write(0, 1, 'Is this correct?')
            elif(code==2001):#Yes
                LCD1602.clear()
                LCD1602.write(0, 0, 'Order sent.')
                LCD1602.write(0, 1, 'Request over.')
                url = preurl + "add_meal"
                data = {'room': room, 'order': meal}
                r = requests.post(url, data=json.dumps(data), headers=headers)
                print(r.text)
                time.sleep(2)
                LCD1602.clear()
            elif(code==2002):#No
                LCD1602.clear()
                LCD1602.write(0, 0, 'What would')
                LCD1602.write(5, 1, 'you like?')
                    
            elif(code==9998):#Request to go out
                LCD1602.clear()
                LCD1602.write(0, 0, 'Request received.')
                LCD1602.write(0, 1, 'Please wait...')
                url = preurl + "door/" + room
                data = {'door': 'request'}
                r = requests.patch(url, data=json.dumps(data), headers=headers)
                print(r.text)
                if r.text == '{"message":"accepted"}':
                    LCD1602.clear()
                    LCD1602.write(0, 0, 'Request accepted!')
                    allow = True
                    req_time = float(time.time())
                else:
                    LCD1602.clear()
                    LCD1602.write(0, 0, 'Request rejected!')
                    time.sleep(2)
                    allow = False
                    #LCD1602.clear()
            elif(code==999):#Back to room
                '''
                url = preurl + "door/" + room
                data = {'door': 'back'}
                r = requests.patch(url, data=json.dumps(data), headers=headers)
                print(r.text)
                '''
                close_time = -1
                
                LCD1602.clear()
                LCD1602.write(0, 0, 'Welcome back!')
                LCD1602.write(0, 1, 'Request over.')
                
                LCD1602.clear()
                        
            elif(code==-777):#timeout
                timeout=True
                LCD1602.clear()
                LCD1602.write(0, 0, 'System timeout.')
                LCD1602.write(0, 1, 'Request over.')
                time.sleep(2)
                LCD1602.clear()
                i = i - 1 #not generated due to command
            elif(code==-10000):
                i = i - 1 #not generated due to command
                if (i >= 40):
                    break
                cmdWorking = False
        time.sleep(0.25)
except Exception as err:
    url = preurl + 'error/' + room + '/' + err
    r = requests.get(url, headers = headers)
    print(r.text)
    print(err)
