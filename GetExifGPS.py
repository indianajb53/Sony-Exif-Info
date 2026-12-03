# Shebang for Macbook Only #!/usr/bin/env python3
from logging import root
import sys
import os
import math
import tkinter as tk
from tkinter import ttk  # Import themed widgets
from tkinter import filedialog
from tkinter import scrolledtext
from tkinter import messagebox  # Step 1: Import the messagebox module
import exiftool
from fractions import Fraction
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP, ROUND_HALF_DOWN
import webbrowser
import urllib.parse
import subprocess

# 1. Check if the OS is Windows
IS_WINDOWS = sys.platform == "win32"

# 2. Conditionally import win32api
if IS_WINDOWS:
    try:
        import win32api
        import screeninfo
        import ctypes 
        from ctypes import wintypes
        import winreg
        import shlex
    except ImportError:
        # Fallback if on Windows but pywin32 isn't installed yet
        win32api = None
else:
    win32api = None
    # 1. Check if the OS is Windows
    if sys.platform == "darwin":
        from tkmacosx import Button

# 1. Dynamically append /usr/local/bin to Python's environment path
if "/usr/local/bin" not in os.environ["PATH"]:
    os.environ["PATH"] += os.pathsep + "/usr/local/bin"

# GPS routine to open up Google Maps with Map Coordinats
# 1. Define the routine
def open_maps_callback(latitude, longitude):
    # Fix 2: Explicitly format using the direct positioning URL schema
    maps_url = f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(f'{latitude},{longitude}')}"

    webbrowser.open(maps_url)

def round_altitude(coord):
    """
    Rounds a Altitude to 2 decimal places (~11cm precision).
    Handles negative coordinates symmetrically away from zero.
    """
    d = Decimal(str(coord))
    
    # Positive numbers round UP (away from zero)
    # Negative numbers round DOWN (away from zero, e.g., -122.4194155 -> -122.419416)
    rounding_mode = ROUND_HALF_UP if d >= 0 else ROUND_HALF_DOWN
    
    return float(d.quantize(Decimal('0.11'), rounding=rounding_mode))
   
def round_gps_symmetric(coord):
    """
    Rounds a GPS coordinate to 6 decimal places (~11cm precision).
    Handles negative coordinates symmetrically away from zero.
    """
    d = Decimal(str(coord))
    
    # Positive numbers round UP (away from zero)
    # Negative numbers round DOWN (away from zero, e.g., -122.4194155 -> -122.419416)
    rounding_mode = ROUND_HALF_UP if d >= 0 else ROUND_HALF_DOWN
    
    return float(d.quantize(Decimal('0.000001'), rounding=rounding_mode))

def round_up_aperture(value, decimals=1):
   """Rounds up a floating-point aperture value to a hard-limited maximum number
  of decimal places.
   Args:
       value (float): The initial raw floating-point aperture value.
       decimals (int): The target number of decimal digits to limit the result
         to.
   Returns:
       float: The ceiling-adjusted value matching the targeted precision.
   """
   if value == None:
        return "N/A"

   factor = 10**decimals
   # Use math.ceil to shift the precision boundary and always round upward
   round_aperature =  (math.ceil(value * factor) / factor)

   # Check if the float has no fractional value (e.g., 12.0)
   if isinstance(round_aperature, float) and round_aperature.is_integer():
        return int(round_aperature)  # Converts 12.0 to 12
   return round_aperature  # Leaves 12.5 completely untouched

   return(round_aperature) 

def format_shutter_speed(decimal_val):
    if decimal_val == None:
        return "N/A"
    
    # Convert to fraction and snap to the nearest clean denominator
    frac = Fraction(decimal_val).limit_denominator()
    
    # If the denominator is 1, it's a whole second (or more)
    if frac.denominator == 1:
        return f"{frac.numerator}\""
    
    return f"{frac.numerator}/{frac.denominator}"

def get_metering_mode_name(value):
    """
    Maps standard Exif MeteringMode numerical values to their English descriptors.
    Based on the official Exif specification.
    """
    # Standard mapping according to CIPA DC-008-2012 / Exif specifications
    mapping = {
        0: "Unknown",
        1: "Entire Screen Average",
        2: "Center-weighted average",
        3: "Spot",
        4: "Multi-spot",
        5: "Multi-segment (Pattern)",
        6: "Spot Large",
        255: "Other"
    }
    return mapping.get(value, f"{value}")



def get_focus_mode_name(value):     
    """
    Maps standard Exif MeteringMode numerical values to their English descriptors.
    Based on the official Exif specification.
    """
    # Standard mapping according to CIPA DC-008-2012 / Exif specifications
    mapping = {
        0: "Manual Focus",
        2: "AF-S", # Single-shot Autofocus - When pressing shutter half way or pressing back button focus
        3: "AF-C", # Continuous Focus
        4: "AF-A", # a hybrid focus mode on Sony cameras that automatically switches between Single-shot AF (AF-S) and Continuous AF (AF-C) based on whether your subject is still or moving.
        6: "DMF", # Direct Manual Focus - First You Use Autofocus, then switch to Manual to further adjust Focus
        7: "AF-D" #Depth Map Assist Continuous AF.
    }
    return mapping.get(value, f"Unknown")

def get_area_mode_name(value):
    """
    Maps standard Exif AFAreaMode numerical values to their English descriptors.
    Based on the official Exif specification.
    """
    # Standard mapping according to CIPA DC-008-2012 / Exif specifications
    mapping = {
        0: "Wide",
        1: "Center",
        3: "Flexible Spot",
        4: "Local Flexible Spot",
        8: "Zone",
        9: "Center (Local Area)",
        11: "Zone",
        12: "Expanded Flexible Spot",
        13: "Custom AF Area"
    }
    return mapping.get(value, "")


def get_exposure_program_name(value):
    """
    Maps standard Exif MeteringMode numerical values to their English descriptors.
    Based on the official Exif specification.
    """
    # Standard mapping according to CIPA DC-008-2012 / Exif specifications
    mapping = {
        0: "Unknown",
        1: "Manual(M)",
        2: "Auto program(P)",
        3: "Aperture priority(A)",
        4: "Mode:Shutter priority(S)",
        5: "Creative program",
        6: "Portrait mode",
        7: "Landscape mode"
    }
    return mapping.get(value, f"{value}")
    
    # Routine for decided which Monitor to Display our image on (Using the correct dimensions according to that Monitor's resolution
def get_active_monitor():
    # 1. Get the current cursor coordinates on the virtual desktop
    cursor_x, cursor_y = win32api.GetCursorPos()
    
    # 2. Iterate through monitors to see which one contains the cursor coordinates
    for monitor in screeninfo.get_monitors():
        if (monitor.x <= cursor_x < monitor.x + monitor.width and monitor.y <= cursor_y < monitor.y + monitor.height):
            return monitor
            
    # Fallback to the first monitor if something goes wrong
    return screeninfo.get_monitors()[0]

# Routine to set DPI awareness for Windows platforms
def set_dpi_awareness():
    # Only runs on Windows platforms
    if sys.platform == "win32":
        try:
            # Windows 10 Engine (Version 1703 / Build 15063) or newer
            # 2 = Per-Monitor DPI Aware V2
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                # Older Windows 8.1 / 10 Engine
                # 1 = System DPI Aware
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                # Windows Vista / 7 Engine
                ctypes.windll.user32.SetProcessDPIAware()
                    
        # Define explicit argtypes and restype for safety and correctness
        user32 = ctypes.windll.user32
        user32.GetDpiForWindow.argtypes = [wintypes.HWND]
        user32.GetDpiForWindow.restype = ctypes.c_uint

        # Find window by exact title (Class name set to None)   
        # target_hwnd = user32.FindWindowW(None, "Sony Focus Point Viewer") # This doesnt seem to work yet?

        # Get active window and its DPI
        target_hwnd = user32.GetForegroundWindow()
        dpi = user32.GetDpiForWindow(target_hwnd)
        return dpi
    return 96  # Default DPI for non-Windows platforms

# This Subroutine will launch a Display Focal Point subprocess, passing the filename in as an argument
def open_getfocus(cmd_path, file_path):
    try:
        # CHOICE A: To open another Python script
        # [sys.executable] safely references the currently running Python environment
        # subprocess.Popen([sys.executable, "path/to/your/script.py"])
        # CHOICE B: To open a system application (e.g., Notepad on Windows)
        # subprocess.Popen(["notepad.exe"])
        
        # CHOICE C: To open a specific program file path
        subprocess.Popen([cmd_path, file_path])

    except Exception as e:
        # Step 2: Replace print("Error: Input cannot be empty!") with showerror
        messagebox.showerror(
            title="Error opening (Location Display Program)", 
            message=f"{cmd_path}\n{e}"
        )

def get_exif_report(image_path):
    focus_loc = ""
    focas_mode = "Unknown"
    AFAreaMode_text = ""


    """Fetches EXIF data and returns a formatted string report."""
    if not os.path.exists(image_path):
        return f"Error: File '{image_path}' not found."

    target_tags = [
        "File:FileName",
        "EXIF:Make",
        "EXIF:Model",
        "EXIF:LensModel",
        "EXIF:DateTimeOriginal",
        "EXIF:ExposureProgram",
        "EXIF:ExposureTime",
        "EXIF:FNumber",
        "EXIF:ISO",
        "EXIF:FocalLength",
        "EXIF:UserComment",
        "EXIF:MeteringMode",
        "MakerNotes:FocusLocation",
        "MakerNotes:UserComment",
        "MakerNotes:FocusMode",
        "MakerNotes:AFAreaModeSetting",
        "Composite:GPSLatitude",
        "Composite:GPSLongitude",
        "EXIF:GPSAltitude"
    ]

    try:
        # with exiftool.ExifToolHelper(executable=EXIFTOOL_PATH) as et:  - Macbook only
        with exiftool.ExifToolHelper() as et:
            metadata_list = et.get_tags(image_path, tags=target_tags)
            metadata = metadata_list[0] if metadata_list else {}
    except Exception as e:
        return f"Error reading metadata: {e}"

    rounded_lat = 0
    rounded_lon = 0

    # Get Text Values from Numeric Representation passed from EXIF fields
    metering_text = get_metering_mode_name(metadata.get('EXIF:MeteringMode', 'N/A'))
    exposure_program_text = get_exposure_program_name(metadata.get('EXIF:ExposureProgram', 'N/A'))
    focus_mode_text = get_focus_mode_name(metadata.get('MakerNotes:FocusMode', 'N/A'))

    focal_length_tmp = metadata.get('EXIF:FocalLength', 'N/A')
    if focal_length_tmp != "N/A":
        focal_length = f"{focal_length_tmp} mm"
    else:
        focal_length = focal_length_tmp

    AFAreaMode_text = get_area_mode_name(metadata.get('MakerNotes:AFAreaModeSetting', 'N/A'))

    shutter_speed = format_shutter_speed(metadata.get('EXIF:ExposureTime'))
    if shutter_speed != "N/A":
        shutter_speed = shutter_speed + " (Seconds)"

    aperature_fnumber = round_up_aperture(metadata.get('EXIF:FNumber'))
    focus_loc = metadata.get("MakerNotes:FocusLocation")
    if focus_loc:
        focus_loc = " ".join(focus_loc.split()[-2:])                   # We just care about the last 2 characters

    # Get Focal Information from the User Comments exif data field and parse it out to retrieve Focus Point (which later can be used to Display an X Point to show that location on the image if displayed)
    user_comment = metadata.get('EXIF:UserComment') or metadata.get('MakerNotes:UserComment') or "N/A"

    #Retrieve Focus Point from the last 2 positions in the User Comments Field
    
    if user_comment == "N/A":     
        if "manual" in focus_mode_text.lower():
            user_comment = f"{focus_mode_text}"
        else:
            if AFAreaMode_text: 
                user_comment = f"{focus_mode_text} ({AFAreaMode_text})" 
            else:
                user_comment = f"{focus_mode_text}"                            
    else:
        if not focus_loc:
            if "manual"  not in user_comment.lower():
                focus_loc = user_comment.split(",")[-2:]                                # We will use Focus_Loc later if we want to draw cross hairs on a display of the image in a separate window (TBD)
                # Join the list elements using a space as the separator
                focus_loc = " ".join(focus_loc)   

                # Split from the right the focus location which will not be displayed
                user_comment = user_comment.rsplit(',', 3)[0]
                user_comment = user_comment.replace(",", " ")
        else:
            if "manual" in focus_mode_text.lower():
                user_comment = f"{focus_mode_text}"
            else:
                if AFAreaMode_text != "": 
                    user_comment = f"{focus_mode_text} ({AFAreaMode_text})" 
                else:
                    user_comment = f"{focus_mode_text}"       

    # Build the report string
    ################# Definition of the Dashed Report Line #############    
    dashlength = 50
    ####################################################################

    report = []
    report.append("=" * dashlength)
    report.append("                IMAGE METADATA REPORT")
    report.append("=" * dashlength)
    report.append(f" File Name:     {metadata.get('File:FileName', 'N/A')}")
    report.append(f" Camera Make:   {metadata.get('EXIF:Make', 'N/A')}")
    report.append(f" Camera Model:  {metadata.get('EXIF:Model', 'N/A')}")
    report.append(f" Lens Model:    {metadata.get('EXIF:LensModel', 'N/A')}")
    report.append(f" Date/Time:     {metadata.get('EXIF:DateTimeOriginal', 'N/A')}")
    report.append(f" Exposure Prog: {exposure_program_text}")
    #
    report.append(f" Shutter Speed: {shutter_speed}")
    #
    report.append(f" Aperture:      {aperature_fnumber}")
    report.append(f" ISO:           {metadata.get('EXIF:ISO', 'N/A')}")
    #
    report.append(f" Focal Length:  {focal_length}")
    #
    report.append(f" Focus Mode:    {user_comment}")
    report.append(f" Metering Mode: {metering_text}")
    
    report.append("-" * dashlength)
    report.append(" GEOLOCATION DATA")
    report.append("-" * dashlength)

    # Get GPS Coordinates and Round to 6 Decimal Places (~11cm Precision)
    
    lat= metadata.get('Composite:GPSLatitude', 'N/A')

    if (lat != 'N/A'):rounded_lat = round_gps_symmetric(lat)
    else: rounded_lat = lat  # keep the original value if it's 'N/A'

    lon = metadata.get('Composite:GPSLongitude', 'N/A')

    if (lon != 'N/A'):rounded_lon = round_gps_symmetric(lon)
    else: rounded_lon = lon # keep the original value if it's 'N/A'

    alt = metadata.get('EXIF:GPSAltitude', 'N/A')
        
    report.append(f" Latitude:  {rounded_lat}")
    report.append(f" Longitude: {rounded_lon}")
    report.append(f" Altitude:  {alt}")
    report.append("=" * dashlength)

    return "\n".join(report), rounded_lat, rounded_lon, focus_mode_text
    

# Initialize the main Tkinter window
class ExifViewerApp:
    def __init__(self, root, initial_image=None):
        self.root = root
        self.root.title("EXIF Metadata Viewer")
        self.target_monitor = None
        
        # Center the window on the screen
        # Get the user's screen width and height
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()

        
        # Set Display Focus Program Path to None by default, will be set later if on Windows
        self.display_exe_path = None
        
        if sys.platform == "win32":
            # Execute this before creating any UI windows (Tkinter, PyQt, PySide, etc.)
            self.dpi = set_dpi_awareness()      #144 for 3840x2160 and 96 for 1920x1080 

            # Retrieve Which Monitor that we are starting the program script from
            self.target_monitor = get_active_monitor()

            # New Variable Added to see if we are working with a 4k Monitor or other Resolution Monitor.
            monitor_width =  self.target_monitor.width
        
            # Center the window on the screen
            # Get the user's screen width and height
            screen_width = root.winfo_screenwidth()
            screen_height = root.winfo_screenheight()

            # Setup Default Window Dimensions and Font Sizes for Windows
            window_width = 540
            window_height = 480
            
            if monitor_width == 3840:
                        window_width = 840
                        window_height = 803
                        self.labelFont = ("Helvetica", 18, "bold")
                        self.TextFont = ("Courier", 20, "bold")  
                        
            elif monitor_width == 1920:                                        
                    window_width =  540
                    window_height = 480
                    self.labelFont = ("Helvetica", 11, "bold")
                    self.TextFont = ("Courier", 12, "bold") 
                    
            else: # Unknown DPI, fallback to default sizes and fonts
                window_width = 896
                window_height = 856
                self.labelFont = ("Helvetica", 20, "bold")
                self.TextFont = ("Courier", 22, "bold") 
                        

            # Retrieve precise path to the Display Focus Program under HKEY_CLASSES_ROOT
            # Get the Path to the Sony Focus Info (Display) Command from the Registry
            reg_path = r"*\shell\Sony Focus Info\command"
            try:
                # Open the key with read access
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, reg_path, 0, winreg.KEY_READ) as key:
                    # The 'Default' value of a key is fetched by passing an empty string ""
                    exe_path, data_type = winreg.QueryValueEx(key, "")
                    # shlex.split cleanly handles quotes and spaces
                    parsed_parts = shlex.split(exe_path)
                    self.display_exe_path = parsed_parts[0]
            except FileNotFoundError:
                    self.display_exe_path = None

        # Check of Operating System is MacOs
        elif sys.platform == "darwin":
          
            # Set Windows Size and Margins for (Typical Macbook )
            if screen_width == 1440: 
                window_width = 540
                window_height = 450
            else:
                window_width = 540
                window_height = 450
                
            self.labelFont = ("SF Pro", 8, "bold")
            self.TextFont = ("Courier", 12, "bold")
    
        if sys.platform == "win32":
            
            # Get the Target Monitor in case we are on the second Monitor

            x_pos = self.target_monitor.x 
            y_pos = self.target_monitor.y

            # Calculate the X and Y coordinates to center the window
            x = x_pos + (self.target_monitor.width - window_width) // 2 - 80
            y = y_pos + (self.target_monitor.height - window_height) // 2 - 80
        else:
            x = (screen_width - window_width) // 2
            y = (screen_height - window_height) // 2


        # Apply the dimensions and position using the geometry string format
        # Format: "widthxheight+X+Y"
        root.geometry(f"{window_width}x{window_height}+{x}+{y}")

        # Top Frame for File Selection
        self.top_frame = tk.Frame(root, padx=20, pady=1)
        self.top_frame.pack(fill=tk.X)
        
        self.btn_browse = tk.Button(self.top_frame, text="Open Image File", font=self.labelFont, command=self.browse_file)
        self.btn_browse.pack(side=tk.LEFT)

        self.lbl_path = tk.Label(self.top_frame, text="No file selected", textvar="",  font=self.labelFont, anchor="w", fg="gray")
        self.lbl_path.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        
        # Main Text Area for Output Display
        self.text_area = scrolledtext.ScrolledText(root, font=self.TextFont, wrap=tk.NONE)
        self.text_area.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
   
        self.button_container = tk.Frame(root) # This container will hold the Google Maps button and will be shown/hidden based on GPS data availability

        ############ New Button Container ###############
        self.button_container1 = tk.Frame(root,width=30, height=30)  # Container for Map GPS Button
        self.button_container1.pack(side=tk.LEFT,fill=tk.X)          # Container for Map GPS Button
        self.button_container2 = tk.Frame(root,width=30, height=30)  # Container for Focus Location Button  
        self.button_container2.pack(side=tk.RIGHT,fill=tk.X)         # Container for Focus Location Button  
        # Create a style for the themed button
        #################################################

        if sys.platform == "darwin":
            # This will successfully display a blue background on macOS!
            self.maps_button = Button(self.button_container1,text="Open in Google Maps", bg="green", fg="white")
        else:
            self.maps_button = tk.Button(self.button_container1, text="Open in Google Maps", bg="green", fg="white", font=self.labelFont)   
        
        self.maps_button.pack(fill="x")
        self.maps_button.pack_forget()  # Hide the button if no valid coordinates are present

        if sys.platform == "darwin":
            style = ttk.Style()
            style.configure('Custom.TButton', foreground='blue', font=self.labelFont)
            self.focus_button = ttk.Button(self.button_container2, text="Get Focus Display", style='Custom.TButton')
        else:
            self.focus_button = tk.Button(self.button_container2, text="Get Focus Display", font=self.labelFont, bg="blue", fg="white")

        # Process initial command line argument if provided
        if initial_image and initial_image != "--input": 
            self.display_file_metadata(initial_image)

    def browse_file(self):
        """Opens a file dialog to select an image."""
        file_path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.tiff *.cr2 *.nef *.arw"), ("All Files", "*.*")]
        )
        if file_path:
            self.display_file_metadata(file_path)

    def display_file_metadata(self, file_path):
        """Fetches metadata and renders it to the text area widget."""
        self.lbl_path.config(text=os.path.basename(file_path), fg="black")

        self.text_area.configure(state="normal") 
        # Clear old text
        self.text_area.delete('1.0', tk.END)
        
        # Fetch new data
        report_output, rounded_lat, rounded_lon, focus_mode_text = get_exif_report(file_path)
        # Write to display
        self.text_area.insert(tk.END, report_output)
        
        # Figure out how many Lines are in the display
        total_lines = int(self.text_area.index('end-1c').split('.')[0])
        # Set the height to match your lines (e.g., capping it at a max of 15 lines 
        # so it leaves comfortable room for the button on smaller screens)
        bounded_height = max(2, min(total_lines, 15)) 
        self.text_area.config(height=bounded_height)
        

        # 3. Disable the widget again to block user typing
        self.text_area.configure(state="disabled") 

        # If Valid GPS Coordinates then Show Map Button on Display
        if (rounded_lat == 'N/A' and rounded_lon == 'N/A'):
            #    self.button_container.place_forget()
                self.maps_button.pack_forget()
                rounded_lat = None
                rounded_lon = None
        else:
                self.maps_button.config(command=lambda: open_maps_callback(rounded_lat, rounded_lon))
                self.maps_button.pack(side=tk.BOTTOM, anchor=tk.SW, padx=5, pady=1)
                
        if focus_mode_text == "Manual Focus":
            self.focus_button.pack_forget()  # Hide the button if no valid coordinates are present
        else:
            if self.display_exe_path:
                self.focus_button.config(command=lambda: open_getfocus(self.display_exe_path,file_path))
                self.focus_button.pack(side=tk.BOTTOM, anchor=tk.SE, padx=31, pady=1)

if __name__ == "__main__":
    # Check for drag-and-drop or terminal arguments
    image_argument = sys.argv[1] if len(sys.argv) > 1 else None

    # Start Tkinter application
    root = tk.Tk()
    app = ExifViewerApp(root, initial_image=image_argument)
    root.mainloop()

