import time
import RPi.GPIO as gpio

CONTROL_PIN = 17
PWM_FREQ = 50
STEP = 15

gpio.setmode(gpio.BCM)
gpio.setup(CONTROL_PIN,gpio.OUT)

pwm = gpio.PWM(CONTROL_PIN,gpio.OUT)
pwm.start(0)

def angle_to_duty_cycle(angle=0):
    duty_cycle = (0.05*PWM_FREQ)+(0.19*PWM_FREQ*angle/180)
    return duty_cycle

def switch2deg(deg):
    dc = angle_to_duty_cycle(deg)
    pwm.ChangeDutyCycle(dc)
    
degrees = [180,0]

for deg in degrees:
    switch2deg(deg)
    time.sleep(0.5)
    
pwm.stop()
gpio.cleanup()