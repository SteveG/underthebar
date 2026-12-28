from pathlib import Path
import os
import shutil
import json
import http.server
import socketserver

from datetime import datetime, timedelta
import requests, json
import webbrowser


import secrets
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta, timezone
import time
import re
import sys

class Server(socketserver.TCPServer):

    # Avoid "address already used" error when frequently restarting the script 
    allow_reuse_address = True
    timeout = 60


class Handler(http.server.BaseHTTPRequestHandler):

    def do_GET(self):
        try:
            # Parse query parameters from the incoming callback URL
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            returned_state = params.get("state", [None])[0]
            auth_code = params.get("code", [None])[0]
            
            # Compare against the state stored on the server instance
            if returned_state != self.server.expected_state:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Error: State mismatch. Possible CSRF attack.")
                return
            
            # Save the captured code onto the server so the main script can read it
            self.server.auth_code = auth_code

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Login successful! You can close this tab.")
            return

        except:
            
            self.send_response(200, "OK")
            self.end_headers()
            self.wfile.write("Failed. Exception occurred. Didn't find code.".encode("utf-8"))

        # note had to add this to allow server to work properly when run in window without console
    def log_message(self, format, *args):
        return

#
# THIS IS WHERE YOU ADD THE HEVY API DETAILS
#
cl_id = None   # put you strava api client id here
cl_secret = None  # put your strava api client secret here


def do_login():
    print("starting hevy_public_api > do_login)")


    
        
    if cl_id == None or cl_secret == None:
        print("NEED TO ADD YOUR HEVY API DETAILS TO hevy_public_api.py !!!\n"*5)
        return 404

    get_token_url = False
    get_token_refresh = False
    get_token_access = True

    # Check if we're logged in to hevy
    # The folder to access/store data files
    home_folder = str(Path.home())
    utb_folder = home_folder + "/.underthebar"

    if not os.path.exists(utb_folder):
        os.makedirs(utb_folder)
        os.makedirs(utb_folder+"/temp")


    session_data = {}
    if os.path.exists(utb_folder+"/session.json"):  
        with open(utb_folder+"/session.json", 'r') as file:
            session_data = json.load(file)
    else:
        pass
    if "hevy-public-token-refresh" in session_data:
        get_token_url = False
        print("Hevy already logged in")
    else:
        get_token_url = True
        print("Hevy not logged in")

    # If we're not logged in first step is to get a URL and go to the web browser
    if get_token_url:
    
        # Generates an 8-character alphanumeric string (e.g., 'kL9mN2pQ')
        state = secrets.token_urlsafe(8)
    
        url = "https://hevy.com/oauth/authorize?client_id="+cl_id+"&redirect_uri=http://localhost:8888/authorization&state="+state

        print(url)
        #print("Go to the url and with dev tools obtain the returned 'code'. Update this file.")
        
        webbrowser.open(url, new=1, autoraise=True)
        #sys.exit()

        # Here we run a web server to catch the redirect from strava, single request server only
        print("Waiting for web browser response ....")
        with Server(("", 8888), Handler) as httpd:
            httpd.expected_state = state
            httpd.auth_code = None
            httpd.handle_request()
            
            if httpd.auth_code:
                hevy_auth_code = httpd.auth_code
                print("Success getting Hevy code", hevy_auth_code)
            else:
                print("Failed getting Hevy code")
                sys.exit()

        get_token_refresh = True
    #sys.exit()

    # Next part of logging in is to get current refresh/access tokens using the code we received
    if get_token_refresh:
        token_url = "https://hevy.com/api/token"
        payload = {
            "grant_type": "authorization_code",
            "code": hevy_auth_code,
            "client_id": cl_id,
            "client_secret": cl_secret
        }

        # Passing a dict to `data=` automatically encodes it as application/x-www-form-urlencoded
        token_res = requests.post(token_url, data=payload, timeout=10)
        token_res.raise_for_status()  # Raises an HTTPError if the request failed (4xx/5xx)

        tokens = token_res.json()
        access_token = tokens["access_token"]
        refresh_token = tokens["refresh_token"]
        user_id = tokens["user_id"]
        seconds_from_now = tokens["expires_in"]
        
        expiry_dt = datetime.now(timezone.utc) + timedelta(seconds=seconds_from_now-60)
        expiry_timestamp = expiry_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        
        session_data["access_token"] = access_token
        session_data["refresh_token"] = refresh_token
        session_data["user-id"] = user_id
        session_data["expires_at"] = expiry_timestamp
        with open(utb_folder+"/session.json", 'w') as file:
            json.dump(session_data,file)

        user_folder = utb_folder + "/user_"+user_id
        if not os.path.exists(user_folder):
            os.makedirs(user_folder)
            os.makedirs(user_folder+"/workouts")
            os.makedirs(user_folder+"/routines")
            os.makedirs(user_folder+"/body_measurements")
            os.makedirs(user_folder+"/exercise_templates")

        #download profile pic
        imageurl = tokens["profile_pic"]
        response = requests.get(imageurl, stream=True)
        if response.status_code == 200:
            with open(utb_folder+"/user_"+user_id+"/profileimage", 'wb') as out_file:
                shutil.copyfileobj(response.raw, out_file)


        #print(tokens)
        print("Access token acquired!")
        

    
#
# Simple method to log out. We'll delete the user id and auth-token from the sessions file
# Updated for access/refresh tokens update from Hevy API
#
def logout():
    # The folder to access/store data files
    home_folder = str(Path.home())
    utb_folder = home_folder + "/.underthebar"
    session_data = {}
    if os.path.exists(utb_folder+"/session.json"):	
        with open(utb_folder+"/session.json", 'r') as file:
            session_data = json.load(file)
    else:
        return True
    #del session_data["auth-token"]
    del session_data["access_token"]
    del session_data["expires_at"]
    del session_data["refresh_token"]
    del session_data["user-id"]
    with open(utb_folder+"/session.json", 'w') as f:
        json.dump({},f)
    return True

#
# Simple check to see if we have a current token saved indicating we are logged in
# If logged in return (True, User_Folder, Access_Token) else (False, None, None)
#
# Updated for access/refresh tokens update from Hevy API
#
def is_logged_in():
    #print("checking if logged into Hevy")
    # The folder to access/store data files
    home_folder = str(Path.home())
    utb_folder = home_folder + "/.underthebar"
	
    session_data = {}
    if os.path.exists(utb_folder+"/session.json"):	
        with open(utb_folder+"/session.json", 'r') as file:
            session_data = json.load(file)
    else:
        return False, None, None
	
    if not {"access_token", "refresh_token"}.issubset(session_data):
        return False, None, None
    access_token = session_data["access_token"]
    access_token_expiry = session_data["expires_at"]
    refresh_token = session_data["refresh_token"]

    if access_token_expiry < datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"):
        print("Tokens expired, refreshing")
        access_token = update_tokens(access_token, refresh_token)
        if not access_token:
            return False, None, None
    else:
        #print("Tokens good, logged in")
        pass
    # this is the folder we'll save the data file to
    #if "user-id" not in session_data:
    #    print("Fetching account basics")
    #    details = fetch_account(access_token)
    #    if details[0]:
    #        session_data["user-id"] = details[1]
    user_folder = utb_folder + "/user_" + session_data["user-id"]	
    try:
        return True, user_folder, access_token
    except:
        return False, None, "Except"

#
# Takes the old Hevy access tokens and requests new access tokens
#
def update_tokens(old_access_token, old_refresh_token):
    home_folder = str(Path.home())
    utb_folder = home_folder + "/.underthebar"

    s = requests.Session()
    
    payload = {
        "grant_type": "refresh_token",
        "refresh_token": old_refresh_token,
        "client_id": cl_id,
        "client_secret": cl_secret
    }

    r = s.post('https://hevy.com/api/token', json=payload)
    #print(r.status_code, r.request.headers, r.request.body)
    #print("")
    #print(r.json())
    if r.status_code == 200:
        returned_json = r.json()
        access_token = returned_json["access_token"]
        print("Access_Token", access_token)
        
        seconds_from_now = returned_json["expires_in"]
        expiry_dt = datetime.now(timezone.utc) + timedelta(seconds=seconds_from_now-60)
        expiry_timestamp = expiry_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        access_token_expiry = expiry_timestamp
        print("Expires_At", access_token_expiry)
        
        refresh_token = returned_json["refresh_token"]
        print("Refresh_Token", refresh_token)

        with open(utb_folder+"/session.json", 'r') as file:
            session_data = json.load(file)
        session_data["access_token"] = access_token
        session_data["expires_at"] = access_token_expiry
        session_data["refresh_token"] = refresh_token
        with open(utb_folder+"/session.json", 'w') as f:
            json.dump(session_data,f)

        return access_token # return the new access token so it can get used directly
	
    else:
        print("Failed to update tokens")
        return False

#
# Updates a local JSON file and returns a http status code indicating success.
# We return 404 for when asking for an unknown API call, and 403 when we are not logged in
#
def update_generic(to_update):
    # Make sure user is logged in, have their folder, and auth-token
    user_data = is_logged_in()
    if user_data[0] == False:
        return 403
    user_folder = user_data[1]
    auth_token = user_data[2]
    
    hevy_headers={"Authorization":"Bearer "+auth_token}
    
    	# The accessible API calls for this method
    lookup = {"user_info":"https://api.hevyapp.com/v1/user/info",
#        "user_preferences":"https://api.hevyapp.com/user_preferences",
#        "body_measurements":"https://api.hevyapp.com/body_measurements",
        "workout_count":"https://api.hevyapp.com/v1/workouts/count",
#        "set_personal_records":"https://api.hevyapp.com/set_personal_records",
#        "user_subscription":"https://api.hevyapp.com/user_subscription",
#        "suggested_users":"https://api.hevyapp.com/suggested_users",
        }
    # Fail if to_update is not in the list
    if to_update not in lookup.keys():
        return 404
	
    update_url = lookup[to_update]
    filename = to_update + ".json"
    
    # Check if the file already exists, if it does we'll send the server the Etag so we only get an update
    update_data = None
    if os.path.exists(user_folder+"/"+filename):	
        with open(user_folder+"/"+filename, 'r') as file:
            update_data = json.load(file)
        hevy_headers["if-none-match"] = update_data["Etag"]
    
    s = requests.Session()
    r = s.get(update_url, headers=hevy_headers)
    print("Request sent,",to_update, "response:", r.status_code)
    
    if r.status_code == 200:
        data = r.json()
        #print(r.headers)
        #print(data)
        new_data = {"data":data, "Etag":r.headers['Etag']}
        with open(user_folder+"/"+filename, 'w') as f:
            json.dump(new_data, f)
        print(" - - updated")
        return 200
    elif r.status_code == 304:
        print(" - - already up to date")
        return 304
    
    else:
        print(" - - error:", r.status_code)
        return r.status_code

#
# Batch downloads JSON workout files
# This should be used when wanting to bulk download workout files.
# Hevy returns a number workouts in pages. Idea is to keep calling each available page.
# UI is expected to run the loops so that it updates progress to user
#
def batch_download(data_request="workouts", page=1):
	# Make sure user is logged in, have their folder, and auth-token
    user_data = is_logged_in()
    if user_data[0] == False:
        return 403
    user_folder = user_data[1]
    auth_token = user_data[2]
    
    hevy_headers={"Authorization":"Bearer "+auth_token}

    # Workouts subfolder
    workouts_folder = user_folder + "/workouts"
    url = f"https://api.hevyapp.com/v1/workouts?page={page}&pageSize=10"
    
    # Create the folder if it doesn't exist
    if not os.path.exists(workouts_folder):
        os.makedirs(workouts_folder)      
    
    match data_request:
        case "workouts":
            # write the current time to a file for future syncing
            if page==1: # Only do it on the first page in case the most recent get updated during the processing.
                utc_now = (datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"))
                # Write to a JSON file
                filename=workouts_folder+"/"+"UPDATED.json"
                with open(filename, "w", encoding="utf-8") as f:
                    json.dump({"timestamp": utc_now}, f, indent=4)
            pass #already setup that case as default
        case "workout_events":
            workouts_folder = user_folder + "/workouts"

            if os.path.exists(workouts_folder+"/"+"UPDATED.json"):
                # Get the last sync time from the folder
                with open(workouts_folder+"/"+"UPDATED.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                timestamp = data["timestamp"]
            else:
                timestamp = "1970-01-01T00:00:00Z"
            
            url = f"https://api.hevyapp.com/v1/workouts/events?page={page}&pageSize=10&since={timestamp}"
            
        case "routines":
            workouts_folder = user_folder + "/routines"
            url = f"https://api.hevyapp.com/v1/routines?page={page}&pageSize=10"

            # Delete all the existing routines first
            if page ==1:
                folder = Path(workouts_folder)
                for file in folder.glob("*.json"):
                    if file.is_file():
                        file.unlink()

        case "routine_folders":
            workouts_folder = user_folder + "/routine_folders"
            url = f"https://api.hevyapp.com/v1/routine_folders?page={page}&pageSize=10"
        case "exercise_templates":
            workouts_folder = user_folder + "/exercises"
            url = f"https://api.hevyapp.com/v1/exercise_templates?page={page}&pageSize=100"
        case "body_measurements":
            workouts_folder = user_folder + "/body_measurements"
            url = f"https://api.hevyapp.com/v1/body_measurements?page={page}&pageSize=10"
    
    # Create the folder if it doesn't exist
    if not os.path.exists(workouts_folder):
        os.makedirs(workouts_folder)      

	# Now finally do the request for workout files		
    s = requests.Session()	
    r = s.get(url, headers=hevy_headers)
    print("Request sent, batch_download response:", r.status_code)
    if r.status_code == 200:
        data = r.json()
        print(" - - page:",data["page"])
        print(" - - page_count:",data["page_count"])
        havesome = [data["page"], data["page_count"]]
        
        match data_request:
            case "workouts":
        
                for new_workout in data["workouts"]:
                    
                    date_string = new_workout['start_time'][0:10]
                    workoutfilename=workouts_folder+"/"+"workout_"+date_string+"_"+str(new_workout['id'])+".json"
                    updated_time = int(time.mktime(time.strptime(new_workout['updated_at'], '%Y-%m-%dT%H:%M:%S.%fZ')))
                    with open(workoutfilename, 'w') as f:
                        json.dump(new_workout, f)
                    accesstime = int(time.mktime(time.gmtime()))
                    os.utime(workoutfilename, (accesstime, updated_time-0))
			        
                    print(" - - new workout:","workout_"+date_string+"_"+str(new_workout['id'])+".json")
                    
            case "workout_events":
        
                for event in data["events"]:
                    
                    if event["type"] == "updated":
                        new_workout = event["workout"]
                        date_string = new_workout['start_time'][0:10]
                        workoutfilename=workouts_folder+"/"+"workout_"+date_string+"_"+str(new_workout['id'])+".json"
                        updated_time = int(time.mktime(time.strptime(new_workout['updated_at'], '%Y-%m-%dT%H:%M:%S.%fZ')))
                        with open(workoutfilename, 'w') as f:
                            json.dump(new_workout, f)
                        accesstime = int(time.mktime(time.gmtime()))
                        os.utime(workoutfilename, (accesstime, updated_time-0))
			            
                        print(" - - updated workout:","workout_"+date_string+"_"+str(new_workout['id'])+".json")
                    
                    elif event["type"] == "deleted":
                        print("WORKOUT ID WAS DELETED:", event["id"])
                        for file in os.listdir(workouts_folder):
                            match_workout = re.search(f"^workout_.*{event["id"]}.json\\Z",file)
		                    
		                    
                            if match_workout:
                                full_path = os.path.join(workouts_folder, file)
                                # Create the folder if it doesn't exist
                                #if not os.path.exists(workouts_folder+"/deleted"):
                                #    os.makedirs(workouts_folder+"/deleted")   
                                os.remove(full_path)
                                #dest_path = os.path.join(workouts_folder+"/deleted", file)
                                #shutil.move(full_path, dest_path)
                    else:
                        print("UNKNOWN workout_event")
                
                # Update the sync time once we're finished syncing
                if data["page"] == data["page_count"]:
                    utc_now = (datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"))
                    # Write to a JSON file
                    filename=workouts_folder+"/"+"UPDATED.json"
                    with open(filename, "w", encoding="utf-8") as f:
                        json.dump({"timestamp": utc_now}, f, indent=4)
                    
            case "routines":
                for new_workout in data["routines"]:
                
                    workoutfilename=workouts_folder+"/"+"routine_"+str(new_workout['id'])+".json"
                    with open(workoutfilename, 'w') as f:
                        json.dump(new_workout, f)
                    print(" - - new routine:","routine_"+str(new_workout['id'])+".json")
            case "routine_folders":
                for new_workout in data["routine_folders"]:

                    workoutfilename=workouts_folder+"/"+"folder_"+str(new_workout['id'])+".json"
                    with open(workoutfilename, 'w') as f:
                        json.dump(new_workout, f)
                    print(" - - new routine folder:","folder_"+str(new_workout['id'])+".json")
            case "exercise_templates":
                for new_workout in data["exercise_templates"]:

                    workoutfilename=workouts_folder+"/"+"exercise_"+str(new_workout['id'])+".json"
                    with open(workoutfilename, 'w') as f:
                        json.dump(new_workout, f)
                    print(" - - new exercise:","exercise_"+str(new_workout['id'])+".json")
            case "body_measurements":
                for new_workout in data["body_measurements"]:

                    workoutfilename=workouts_folder+"/"+"bodymeasure_"+str(new_workout['date'])+".json"
                    with open(workoutfilename, 'w') as f:
                        json.dump(new_workout, f)
                    print(" - - new body measurement:","bodymeasure_"+str(new_workout['date'])+".json")
        # return 200 and an array with page number of pages total
        return 200, havesome
    else:
        print(" - - error:", r.status_code)
        return r.status_code, False	

#
# Upload an updated workout
#
def put_routine(the_json, routine_id=None):
	# Make sure user is logged in, have their folder, and auth-token
    user_data = is_logged_in()
    if user_data[0] == False:
        return 403
    user_folder = user_data[1]
    auth_token = user_data[2]
    
    hevy_headers={"Authorization":"Bearer "+auth_token}

    s = requests.Session()

    #print("trying to submit:", the_json)
    
	
    r = None
    if routine_id == None:
        routine_id, put_payload = clean_routine_for_put(the_json, False)
        r = s.post('https://api.hevyapp.com/v1/routines', json=put_payload, headers=hevy_headers)
    else:
        routine_id, put_payload = clean_routine_for_put(the_json, True)
        r = s.put('https://api.hevyapp.com/v1/routines/'+routine_id, json=put_payload, headers=hevy_headers)
    print("Upload response:", r.status_code, r.json())
    return r.status_code

# ANNOYING CAN'T JUST SUBMIT the existing JSON, so this cleans it
def clean_routine_for_put(raw_data, include_id):
    # Support passing either {"routine": {...}} or the inner routine dict directly
    routine = raw_data.get("routine", raw_data)
    if include_id:
        routine_id = routine["id"]
    else:
        routine_id = None

    cleaned_payload = {
        "routine": {
            "title": routine["title"],
            "notes": routine.get("notes"),
            "exercises": [
                {
                    "exercise_template_id": ex["exercise_template_id"],
                    "superset_id": ex.get("superset_id"),
                    "rest_seconds": ex.get("rest_seconds"),
                    "notes": ex.get("notes"),
                    "pinned_notes": [
                        {"content": pn["content"]} 
                        for pn in ex.get("pinned_notes", [])
                    ],
                    "sets": [
                        {k: v for k, v in s.items() if k != "index"}
                        for s in ex.get("sets", [])
                    ],
                }
                for ex in routine.get("exercises", [])
            ],
        }
    }
    if not include_id: # can include folder id with new routines
        cleaned_payload["routine"]["folder_id"] = routine.get("folder_id")
    return routine_id, cleaned_payload

# DOES THIS EXIST IN PUBLIC API???
def delete_routine(routine_id):
    # Make sure user is logged in, have their folder, and auth-token
    user_data = is_logged_in()
    if user_data[0] == False:
        return 403
    user_folder = user_data[1]
    auth_token = user_data[2]
    
    hevy_headers={"Authorization":"Bearer "+auth_token}

    s = requests.Session()	
    r = s.delete('https://api.hevyapp.com/v1/routines/'+routine_id, headers=hevy_headers)
    return r.status_code, False




if __name__ == "__main__":
    #do_login()
    logged_in = is_logged_in()[0]
    print("Already logged in:",logged_in)
    if not logged_in:
        do_login()
        
    update_generic("user_info")
    update_generic("workout_count")
    
    # download all workouts
    batch_loop = 1
    while batch_loop:
        print("attempting download of page:",batch_loop)
        status = batch_download("workout_events", batch_loop)
        if status[1][0] < status[1][1]:
            batch_loop += 1
        else:
            batch_loop = False
            
    # download all routines
#    batch_loop = 1
#    while batch_loop:
#        print("attempting download of page:",batch_loop)
#        status = batch_download("body_measurements", batch_loop)
#        if status[1][0] < status[1][1]:
#            batch_loop += 1
#        else:
#            batch_loop = False
