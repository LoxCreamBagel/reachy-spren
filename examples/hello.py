from reachy_mini import ReachyMini
from reachy_mini.utils import create_head_pose
from scipy.signal import resample
import sounddevice as sd
import numpy as np
import time


def reset_body(mini: ReachyMini):
    print("Resetting body...")
    mini.goto_target(
        head=create_head_pose(),
        antennas=np.deg2rad([0, 0]),
        body_yaw=np.deg2rad(0),
        duration=1.0,
        method='minjerk'
    )

def basic_controls():
    with ReachyMini() as mini:
        
        print("Connected to Reachy Mini!")
        # Move everythin at once
        # this allows interpolation
        
        reset_body(mini)
        
        print("Moving head, antennas and body...")
        mini.goto_target(
            head=create_head_pose(z=10, mm=True),   # Up 10mm
            antennas=np.deg2rad([45, 45]),          # Antennas out
            body_yaw=np.deg2rad(30),                # Turn body 30 degrees
            duration=2.0,                           # move over 2 seconds
            method='minjerk'                        # Smooth acceleration        
        )
        
        print("Done!")
        # set_target is also available
        # Use this for high-frequency control 
        # (e.g., following a joystick or generated trajectory).
        time.sleep(1.0)
        print("Moving head, antennas and body with set_target...")
        
        mini.set_target(
            head=create_head_pose(z=0, mm=True),   # Up 10mm
            antennas=np.deg2rad([-45, -45]),          # Antennas out
            body_yaw=np.deg2rad(-30),                # Turn body 30 degrees
        )
        
        time.sleep(1.0)
        reset_body(mini)
        
def basic_camera():
    with ReachyMini(media_backend="default") as mini:
        print("Connected to Reachy Mini!")
        
        frame = mini.media.get_frame()
        print(f"Frame captured: {frame.shape}")


def wiggle_antennas():
    # Connect to the running daemon
    with ReachyMini() as mini:
        print("Connected to Reachy Mini!")
        
        # Wiggle antennas
        print("Wiggling antennas...")
        mini.goto_target(antennas=[0.5, -0.5], duration=0.5)
        mini.goto_target(antennas=[-0.5, 0.5], duration=0.5)
        mini.goto_target(antennas=[0.0, 0.0], duration=0.5)
        
        print("Done!")

def audio_example():
    with ReachyMini(media_backend="default") as mini:
        # Initialization of the Reachy Mini object with audio backend
        # After this point, both audio devices (input/output) 
        # will be seen as busy by other applications!
        
        diagnostics(mini)
        
        print("Audio devices initialized. Recording and playing audio...")
        mini.media.start_recording()
        mini.media.start_playing()
        
        # Wait for the audio devices to be ready
        time.sleep(1.0)  
        
        # Create a buffer to store the recorded audio samples
        chunks = []
        end = time.time() + 5.0  # Record for 5 seconds
        while time.time() < end:
            sample = mini.media.get_audio_sample()
            if sample is not None:
                chunks.append(sample)
            else:
                time.sleep(0.01)  # Sleep briefly to avoid busy waiting
        
        if not chunks:
            raise RuntimeError("No audio received from the input device")
        
        print("Recording complete. Playing back the recorded audio...")
        # record
        samples = np.concatenate(chunks, axis=0)
        
        # Resample (if needed)
        out_len = int(len(samples)
                      * mini.media.get_output_audio_samplerate()
                      / mini.media.get_input_audio_samplerate())
        
        samples = resample(samples, out_len)
        
        # Play
        mini.media.push_audio_sample(samples)
        playback_duration = len(samples) / mini.media.get_output_audio_samplerate()
        time.sleep(playback_duration)
        
        # Get Direction of Arrival
        try:
            result = mini.media.get_DoA()
            if result is not None:
                doa, is_speech_detected = result
                print(f"Direction of Arrival: {doa} radians, Speech detected: {is_speech_detected}")
            else:
                print("DoA not available (no ReSpeaker array)")
        except Exception as e:
            print(f"DoA not available in this setup: {e}")

        # Release audio devices (input/output)
        mini.media.stop_recording()
        mini.media.stop_playing()
        print("Audio devices released.")
    

def diagnostics(mini: ReachyMini):
    print("Running diagnostics...")
    print(f"Sound Device: {sd.query_devices()}")
    print(f'Audio input samplerate: {mini.media.get_input_audio_samplerate()} Hz')
    print(f'Audio output samplerate: {mini.media.get_output_audio_samplerate()} Hz')
    
    print("Diagnostics complete.")        

if __name__ == "__main__":
    wiggle_antennas()
    basic_controls()
    # basic_camera()
    # audio_example()
    