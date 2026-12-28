#!/usr/bin/env python3
"""Hevy API

Provides the methods for interacting with the Hevy API
"""

import requests
import json
import os
import getpass
import re
import time
import datetime
import shutil

from pathlib import Path
import concurrent.futures 

# Basic headers to use throughout
BASIC_HEADERS = {
	'x-api-key': 'with_great_power',
	'Content-Type': 'application/json',
	'accept-encoding':'gzip',
}

#
# Temporary work around method of logging in - requires that a valid access_token and refresh_token are provided
# Gets refreshed tokens and then downloads account.json, the profile pic, and the workout_count
# Returns 200 if all successful
#	
def temp_login(old_access_token, old_refresh_token):
	home_folder = str(Path.home())
	utb_folder = home_folder + "/.underthebar"

	if not os.path.exists(utb_folder):
		os.makedirs(utb_folder)
		os.makedirs(utb_folder+"/temp")

	headers = BASIC_HEADERS.copy()
	
	s = requests.Session()
	

	temp_token = "Bearer "+old_access_token
	s.headers.update({'Authorization': temp_token})
	
	#r = s.get("https://api.hevyapp.com/workout_count", headers=headers)
	#print(r.status_code, r.json())
	the_json = {'refresh_token': old_refresh_token}
	r = s.post('https://api.hevyapp.com/auth/refresh_token', json=the_json, headers=headers)
	print(r.status_code, r.request.headers, r.request.body)
	print("")
	print(r.json())
	if r.status_code == 200:
		returned_json = r.json()
		access_token = returned_json["access_token"]
		print("Access_Token", access_token)
		access_token_expiry = returned_json["expires_at"]
		print("Expires_At", access_token_expiry)
		refresh_token = returned_json["refresh_token"]
		print("Refresh_Token", refresh_token)
		
		s.headers.update({'Authorization': "Bearer "+access_token})
		
	
	
		r = s.get("https://api.hevyapp.com/account", headers=headers)
		if r.status_code == 200:
			data = r.json()
			
			account_data = {"data":data, "Etag":r.headers['Etag']}
			#print(json.dumps(r.json(), indent=4, sort_keys=True))
			
			user_id = data["id"]
			
			user_folder = utb_folder + "/user_"+user_id
	
			if not os.path.exists(user_folder):
				os.makedirs(user_folder)
				os.makedirs(user_folder+"/workouts")
				os.makedirs(user_folder+"/routines")
			
			with open(utb_folder+"/session.json", 'w') as f:
				json.dump({"access_token":access_token, "expires_at":access_token_expiry, "refresh_token":refresh_token, "user-id":user_id},f)
			
			with open(user_folder+"/account.json", 'w') as f:
				json.dump(account_data, f)
			
			if "profile_pic" in data:
				imageurl = data["profile_pic"]
				response = requests.get(imageurl, stream=True)
				if response.status_code == 200:
					with open(user_folder+"/profileimage", 'wb') as out_file:
						shutil.copyfileobj(response.raw, out_file)
						
					r = s.get("https://api.hevyapp.com/workout_count", headers=headers)
					if r.status_code == 200:
						data = r.json()
						
						workout_count = {"data":data, "Etag":r.headers['Etag']}
						#print(json.dumps(r.json(), indent=4, sort_keys=True))
						
						with open(user_folder+"/workout_count.json", 'w') as f:
							json.dump(workout_count, f)
							
						return 200
					return r.status_code
			return 200
		else:
			print("Obtaining account details failed...")
			return r.status_code
			
	else:
		print("Obtaining tokens failed...")
		return r.status_code

#
# Temporary work around method of logging in - this will check firefox cookies and take the firefox hevy session
# Returns True if all successful
#	
#import browsercookie
import urllib.parse
def cookie_login():
	cj = browsercookie.firefox()
	for cookie in cj:
		if cookie.domain == "hevy.com" and cookie.name == "auth2.0-token":
			#print(cookie.value)
			cookie_json = json.loads(urllib.parse.unquote(cookie.value))
			login = temp_login(cookie_json["access_token"], cookie_json["refresh_token"])
			if login == 200:
				print("successful login via cookie search")
				return True
			else:
				print("failed login via cookie search")
	return False			
#
# Takes the old Hevy access tokens and requests new access tokens
#
def update_tokens(old_access_token, old_refresh_token):
	home_folder = str(Path.home())
	utb_folder = home_folder + "/.underthebar"

	headers = BASIC_HEADERS.copy()
	
	s = requests.Session()
	
	temp_token = "Bearer " + old_access_token
	s.headers.update({'Authorization': temp_token})
	
	the_json = {'refresh_token': old_refresh_token}
	r = s.post('https://api.hevyapp.com/auth/refresh_token', json=the_json, headers=headers)
	#print(r.status_code, r.request.headers, r.request.body)
	#print("")
	#print(r.json())
	if r.status_code == 200:
		returned_json = r.json()
		access_token = returned_json["access_token"]
		print("Access_Token", access_token)
		access_token_expiry = returned_json["expires_at"]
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
# Simple method to provide a login prompt on command line, which is then just passed to login below
# Currently broken due to Hevy API changes
#
def login_cli():
	user = input("Please input a username: ")
	password = getpass.getpass()

	
	return login(user,password)

#
# Login method taking a username and password
# Logs in and then downloads account.json, the profile pic, and the workout_count
# Returns 200 if all successful
# Currently broken due to Hevy API changes
#	
def login(user, password):
	home_folder = str(Path.home())
	utb_folder = home_folder + "/.underthebar"

	if not os.path.exists(utb_folder):
		os.makedirs(utb_folder)
		os.makedirs(utb_folder+"/temp")

	headers = BASIC_HEADERS.copy()
	
	# Post username and password to Hevy
	s = requests.Session()
	
	print(headers)
	#return 101
	r = s.post('https://api.hevyapp.com/login', data=json.dumps({'emailOrUsername':user,'password':password}), headers=headers)
	print(r.status_code, r.request.headers, r.request.body)
	
	if r.status_code == 200:
		json_content = r.json()
		print(json.dumps(indent=2))
		return r.status_code
		
		s.headers.update({'auth-token': json_content['auth_token']})
		
		auth_token = json_content['auth_token']
	
		r = s.get("https://api.hevyapp.com/account", headers=headers)
		if r.status_code == 200:
			data = r.json()
			
			account_data = {"data":data, "Etag":r.headers['Etag']}
			#print(json.dumps(r.json(), indent=4, sort_keys=True))
			
			user_id = data["id"]
			
			user_folder = utb_folder + "/user_"+user_id
	
			if not os.path.exists(user_folder):
				os.makedirs(user_folder)
				os.makedirs(user_folder+"/workouts")
				os.makedirs(user_folder+"/routines")
			
			with open(utb_folder+"/session.json", 'w') as f:
				json.dump({"auth-token":auth_token,"user-id":user_id},f)
			
			with open(user_folder+"/account.json", 'w') as f:
				json.dump(account_data, f)
			
			if "profile_pic" in data:
				imageurl = data["profile_pic"]
				response = requests.get(imageurl, stream=True)
				if response.status_code == 200:
					with open(user_folder+"/profileimage", 'wb') as out_file:
						shutil.copyfileobj(response.raw, out_file)
						
					r = s.get("https://api.hevyapp.com/workout_count", headers=headers)
					if r.status_code == 200:
						data = r.json()
						
						workout_count = {"data":data, "Etag":r.headers['Etag']}
						#print(json.dumps(r.json(), indent=4, sort_keys=True))
						
						with open(user_folder+"/workout_count.json", 'w') as f:
							json.dump(workout_count, f)
							
						return 200
					return r.status_code
			return 200
		else:
			return r.status_code
	else:
    		return r.status_code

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
	
	try:
		#auth_token = session_data["auth-token"]
		#print("accessing session tokens")
		access_token = session_data["access_token"]
		access_token_expiry = session_data["expires_at"]
		refresh_token = session_data["refresh_token"]
		#print("Comparing token expiry with current time", access_token_expiry, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]+"Z")
		if access_token_expiry < datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]+"Z":
			print("Tokens expired, refreshing")
			access_token = update_tokens(access_token, refresh_token)
			if not access_token:
				return False, None, None
		else:
			#print("Tokens good, logged in")
			pass
		# this is the folder we'll save the data file to
		if "user-id" not in session_data:
			print("Fetching account basics")
			details = fetch_account(access_token)
			if details[0]:
				session_data["user-id"] = details[1]
		user_folder = utb_folder + "/user_" + session_data["user-id"]	
		return True, user_folder, access_token
	except:
		return False, None, None

# this pulls account info and profile pic for when first logging in
def fetch_account(access_token):
	home_folder = str(Path.home())
	utb_folder = home_folder + "/.underthebar"

	if not os.path.exists(utb_folder):
		os.makedirs(utb_folder)
		os.makedirs(utb_folder+"/temp")

	headers = BASIC_HEADERS.copy()
	
	s = requests.Session()
		
	s.headers.update({'Authorization': "Bearer "+access_token})
	
	r = s.get("https://api.hevyapp.com/account", headers=headers)
	if r.status_code == 200:
		data = r.json()
		
		account_data = {"data":data, "Etag":r.headers['Etag']}
		#print(json.dumps(r.json(), indent=4, sort_keys=True))
		
		user_id = data["id"]
		
		user_folder = utb_folder + "/user_"+user_id

		if not os.path.exists(user_folder):
			os.makedirs(user_folder)
			os.makedirs(user_folder+"/workouts")
			os.makedirs(user_folder+"/routines")
		
		#with open(utb_folder+"/session.json", 'w') as f:
		#	json.dump({"access_token":access_token, "expires_at":access_token_expiry, "refresh_token":refresh_token, "user-id":user_id},f)
		#
		# New logged in so update the session file with the user id, retaining other elements
		session_data = {}
		if os.path.exists(utb_folder+"/session.json"):
			with open(utb_folder+"/session.json", 'r') as file:
				session_data = json.load(file)
		else:
			return False, False
		# potentially not the same user logged in so remove user-id from session
		if "user-id" in session_data:
			del session_data["user-id"]
		session_data["user-id"] = user_id
		with open(utb_folder+"/session.json", 'w') as f:
			json.dump(session_data,f)
		
		with open(user_folder+"/account.json", 'w') as f:
			json.dump(account_data, f)
		
		if "profile_pic" in data:
			imageurl = data["profile_pic"]
			response = requests.get(imageurl, stream=True)
			if response.status_code == 200:
				with open(user_folder+"/profileimage", 'wb') as out_file:
					shutil.copyfileobj(response.raw, out_file)
					
				r = s.get("https://api.hevyapp.com/workout_count", headers=headers)
				if r.status_code == 200:
					data = r.json()
					
					workout_count = {"data":data, "Etag":r.headers['Etag']}
					#print(json.dumps(r.json(), indent=4, sort_keys=True))
					
					with open(user_folder+"/workout_count.json", 'w') as f:
						json.dump(workout_count, f)
					
					print("Found user data, logged in successfully")
					return True,user_id
				return r.status_code
		return 200
	else:
		print("Obtaining account details failed...")
		return r.status_code


#
# Updates a local JSON file and returns a http status code indicating success.
# to_update is the API call to be used. Needs to be from pre-determined list as below in lookup dict.
# API returns a 304 if local file is already up-to-date, or a 200 when providing a new file
# We add 404 for when asking for an unknown API call, and 403 when we are not logged in
#
def update_generic(to_update):
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# The accessible API calls for this method
	lookup = {"account":"https://api.hevyapp.com/account",
		"user_preferences":"https://api.hevyapp.com/user_preferences",
		"body_measurements":"https://api.hevyapp.com/body_measurements",
		"workout_count":"https://api.hevyapp.com/workout_count",
		"set_personal_records":"https://api.hevyapp.com/set_personal_records",
		"user_subscription":"https://api.hevyapp.com/user_subscription",
		"suggested_users":"https://api.hevyapp.com/suggested_users",
		}
	# Fail if to_update is not in the list
	if to_update not in lookup.keys():
		return 404
	
	update_url = lookup[to_update]
	filename = to_update + ".json"

	# Create headers to be used
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token
	
	# Check if the file already exists, if it does we'll send the server the Etag so we only get an update
	update_data = None
	if os.path.exists(user_folder+"/"+filename):	
		with open(user_folder+"/"+filename, 'r') as file:
			update_data = json.load(file)
		headers["if-none-match"] = update_data["Etag"]
	
	# Now finally do the request for the update. If new update then put that in the file and return 200, else return 304
	s = requests.Session()
	r = s.get(update_url, headers=headers)
	if r.status_code == 200:
		data = r.json()
		new_data = {"data":data, "Etag":r.headers['Etag']}
		with open(user_folder+"/"+filename, 'w') as f:
			json.dump(new_data, f)
			
			
		# IF ACCOUNT UPDATED WE ALSO WILL RE-FETCH PROFILE IMAGE
		if to_update == "account":
			try:
				if "profile_pic" in data:
					imageurl = data["profile_pic"]
					response = requests.get(imageurl, stream=True)
					if response.status_code == 200:
						with open(user_folder+"/profileimage", 'wb') as out_file:
							shutil.copyfileobj(response.raw, out_file)
					print("updated profile pic")
			except:	
				pass
			
		return 200
	elif r.status_code == 304:
		return 304

#
# Batch downloads JSON workout files
# This should be used when wanting to bulk download workout files.
# It finds the highest Hevy index in existing downloaded files and requests all new files after that index
# Hevy returns a number of workout files. Idea is to keep calling this until Hevy doesn't return anything.
#
def batch_download():
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]

	# Workouts subfolder
	workouts_folder = user_folder + "/workouts"
	
	# Create the headers to be used
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	# We need to find the highest Hevy workout index in the existing data
	# Last created file won't work if user creates a workout in the past, so go through every file
	fileslist = sorted(os.listdir(workouts_folder))
	localWorkoutCount = len(fileslist)
	
	startIndex = 0
	# brute force which workout has largest index.
	if localWorkoutCount != 0:
		for file in fileslist:
			match_workout = re.search('^workout_([A-Za-z0-9_-]+).json\Z',file)
			if match_workout:
				with open(workouts_folder+"/"+file, 'r') as file:
					temp_data = json.load(file)
					temp_index = temp_data["index"]
					if temp_index >= startIndex:
						startIndex = temp_index +1 # make the start index one after the largest we have
	
	# Now finally do the request for workout files		
	s = requests.Session()	
	r = s.get("https://api.hevyapp.com/workouts_batch/"+str(startIndex), headers=headers)
	if r.status_code == 200:
		data = r.json()
		
		havesome = False
		for new_workout in data:
			havesome = True
			date_string = datetime.datetime.fromtimestamp(new_workout['start_time']).strftime('%Y-%m-%d')
			workoutfilename=workouts_folder+"/"+"workout_"+date_string+"_"+str(new_workout['short_id'])+".json"
			updated_time = int(time.mktime(time.strptime(new_workout['updated_at'], '%Y-%m-%dT%H:%M:%S.%fZ')))
			with open(workoutfilename, 'w') as f:
				json.dump(new_workout, f)
			accesstime = int(time.mktime(time.gmtime()))
			os.utime(workoutfilename, (accesstime, updated_time-0))
			
			print("new workout",workoutfilename)

		# return 200 and a boolean indicating whether Hevy returned new files
		return 200, havesome
	else:
		return r.status_code, False

#
# This uploads all local workout ids and when they were last updated, hevy then returns any changes that have been made on server	
# This should be used when just wanting to get the most recent updates
# It seems inefficient when there are lots of workouts, but I guess any file could be updated at any time...
# Hevy returns isMore indicating whether this should be rerun to collect more updates
#
def workouts_sync_batch():
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	
	# Workouts subfolder	
	workouts_folder = user_folder + "/workouts"
	
	# Create required headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	# Go through all workouts and compile the workout ID and when it was updated
	existing_data = {}
	existing_id_file = {}
	for file in os.listdir(workouts_folder):
		match_workout = re.search('^workout_([A-Za-z0-9_-]+).json\Z',file)
		if match_workout:
			
			f = open(workouts_folder+'/'+file)
			workout_data = json.load(f)
			existing_data[workout_data['id']] = workout_data['updated_at']
			existing_id_file[workout_data['id']] = file
	
	# Post our existing data that we have compiled, and see what gets returned
	s = requests.Session()
	r = s.post('https://api.hevyapp.com/workouts_sync_batch', data=json.dumps(existing_data), headers=headers)
	json_content = r.json()	

	# Save any workouts returned to file, overwriting the old file if it existed
	for updated_workout in json_content['updated']:
		date_string = datetime.datetime.fromtimestamp(updated_workout['start_time']).strftime('%Y-%m-%d')
		workoutfilename=workouts_folder+"/"+"workout_"+date_string+"_"+str(updated_workout['short_id'])+".json"
		updated_time = int(time.mktime(time.strptime(updated_workout['updated_at'], '%Y-%m-%dT%H:%M:%S.%fZ')))
		with open(workoutfilename, 'w') as f:
			json.dump(updated_workout, f)
		accesstime = int(time.mktime(time.gmtime()))
		os.utime(workoutfilename, (accesstime, updated_time-0))
		
		print("updated",workoutfilename)
		
	# Any workouts deleted we'll move our copy of the workout to a deleted folder	
	for deleted_workout in json_content['deleted']:
		deletedir = user_folder+"/deleted"
		if not os.path.exists(deletedir):
			os.makedirs(deletedir)
		print("delete", deleted_workout, existing_id_file[deleted_workout])
		shutil.move(workouts_folder+"/"+existing_id_file[deleted_workout],deletedir+"/"+existing_id_file[deleted_workout])
		
	# Do we need to make this API call again because there is more data available???
	update = False
	if json_content['isMore'] == True:
		update=True	
	
	return (200,update)


#
# Similar to workouts sync batch but for saved routines
#
def routines_sync_batch():
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	
	# Workouts subfolder	
	workouts_folder = user_folder + "/workouts"
	routines_folder = user_folder + "/routines"
	if not os.path.exists(routines_folder):
		os.makedirs(routines_folder)
	
	# Create required headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	# Go through all workouts and compile the workout ID and when it was updated
	existing_data = {}
	existing_id_file = {}
	for file in os.listdir(routines_folder):
		match_workout = re.search('^routine_([A-Za-z0-9_-]+).json\Z',file)
		if match_workout:
			
			f = open(routines_folder+'/'+file)
			workout_data = json.load(f)
			existing_data[workout_data['id']] = workout_data['updated_at']
			existing_id_file[workout_data['id']] = file
	
	# Post our existing data that we have compiled, and see what gets returned
	s = requests.Session()
	r = s.post('https://api.hevyapp.com/routines_sync_batch', data=json.dumps(existing_data), headers=headers)
	json_content = r.json()	
		
	# HEVY RETURNS A SET OF WORKOUTS THAT HAVE BEEN UPDATED or DELETED
	for updated_workout in json_content['updated']:
		routine_id = updated_workout['id']
		workoutfilename=routines_folder+"/"+"routine_"+routine_id+".json"
		with open(workoutfilename, 'w') as f:
			json.dump(updated_workout, f, indent=4)
		
		print("updated",workoutfilename)
		
	# Any workouts deleted we'll move our copy of the workout to a deleted folder	
	for deleted_workout in json_content['deleted']:
		deletedir = routines_folder+"/deleted"
		if not os.path.exists(deletedir):
			os.makedirs(deletedir)
		print("delete", deleted_workout, existing_id_file[deleted_workout])
		shutil.move(routines_folder+"/"+existing_id_file[deleted_workout],deletedir+"/"+existing_id_file[deleted_workout])
		
		# Does a local copy exist as well?
		if os.path.exists(routines_folder+"/modified/"+existing_id_file[deleted_workout]):
			deletedir = routines_folder+"/modified/deleted"
			if not os.path.exists(deletedir):
				os.makedirs(deletedir)
			print("delete", deleted_workout, existing_id_file[deleted_workout])
			shutil.move(routines_folder+"/modified/"+existing_id_file[deleted_workout],deletedir+"/"+existing_id_file[deleted_workout])
		
	# Do we need to make this API call again because there is more data available???
	update = False
	if json_content['isMore'] == True:
		update=True	
	
	return (200,update)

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
	
	
#	# Workouts subfolder	
#	workouts_folder = user_folder + "/workouts"
#	routines_folder = user_folder + "/routines"
	
	# Create required headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	

	#return 200
	s = requests.Session()
	#print('https://api.hevyapp.com/routine/'+routine_id)
	#print(the_json)
	
	r = None
	if routine_id == None:
		r = s.post('https://api.hevyapp.com/routine/', data=json.dumps(the_json), headers=headers)
	else:
		r = s.put('https://api.hevyapp.com/routine/'+routine_id, data=json.dumps(the_json), headers=headers)
	return r.status_code
	#return 400

def delete_routine(routine_id):
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# Create required headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	s = requests.Session()	
	r = s.delete('https://api.hevyapp.com/routine/'+routine_id, headers=headers)
	return r.status_code, False

#	
# Get the Hevy workout feed starting from workout with given index, returns json data
#
def feed_workouts_paged(start_from, user=None, justonenoimages=False):
	#print("feed_workouts_paged",start_from)
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# workout image stuff, set folder, delete old images
	cache_check = False
	img_folder = str(Path.home())+ "/.underthebar/temp/"
	if not os.path.exists(img_folder):
		os.makedirs(img_folder)
		
	# Use ".cache" file to record when we last did a cache clear out, once a day is enough
	if not os.path.exists(os.path.join(img_folder, ".cache")):
		Path(os.path.join(img_folder, ".cache")).touch()
	if os.stat(os.path.join(img_folder,".cache")).st_mtime < time.time() - 1 * 86400:
		cache_check = True
	
	# When starting feed from zero we'll delete the old temp files, 7 day age limit
	if start_from ==0 and cache_check==True:
		print("Clear the old files")
		Path(os.path.join(img_folder, ".cache")).touch()
		for f in os.listdir(img_folder):
			if os.stat(os.path.join(img_folder,f)).st_mtime < time.time() - 7 * 86400:
				os.remove(os.path.join(img_folder,f))
			
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	
	url = "https://api.hevyapp.com/feed_workouts_paged/"
	if user != None:
		url = "https://api.hevyapp.com/user_workouts_paged?username="+user+"&limit=5&offset="+str(start_from)
		if justonenoimages:
			url = "https://api.hevyapp.com/user_workouts_paged?username="+user+"&limit=1&offset="+str(start_from)
		#print(url)
	elif start_from != 0:
		url = url + str(start_from)
	
	# Do the request
	s = requests.Session()	
	r = s.get(url, headers=headers)
	if r.status_code == 200:
	
		data = r.json()
		new_data = {"data":data, "Etag":r.headers['Etag']}
		
		# this bit is for downloading feed workout images, request in parallel
		img_urls = []
		for workout in data["workouts"]:
			if justonenoimages:
				break
			#for img_url in workout["image_urls"]:
			#	img_urls.append(img_url)
			for media in workout["media"]:
				img_urls.append(media["url"])
				if "thumbnail_url" in media:
					img_urls.append(media["thumbnail_url"])
		
		#with concurrent.futures.ThreadPoolExecutor() as exector : 
		#	exector.map(download_img, img_urls)
		# above 2 lines waited for threads to complete, this just starts them and carries on.
		exector =  concurrent.futures.ThreadPoolExecutor() 
		exector.map(download_img, img_urls)
				
		return new_data
	
	elif r.status_code == 304:
		return 304


def download_img(img_url):
	try:
		img_folder = str(Path.home())+ "/.underthebar/temp/"
		file_name = img_url.split("/")[-1]
		
		if not os.path.exists(img_folder+file_name):
			print("start_img: "+file_name)
			response = requests.get(img_url, stream=True)
			with open(img_folder+file_name, 'wb') as out_file:
				shutil.copyfileobj(response.raw, out_file)
			del response
			print("end_img: "+file_name)
		else:
			# If we already have the file, we'll "touch" it to reset its cache period
			Path(os.path.join(img_folder, file_name)).touch()
			print("touched: "+file_name)
	except Exception as e:
		print(e)


#
# Downloads a users profile, and their profile pic
#
def get_user_profile(the_user):
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	profile_url = "https://api.hevyapp.com/user_profile/" + the_user
	#filename = to_update + ".json"

	# Create headers to be used
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	# Now finally do the request for the update. If new update then put that in the file and return 200, else return 304
	s = requests.Session()
	r = s.get(profile_url, headers=headers)
	if r.status_code == 200:
		data = r.json()
		new_data = {"data":data, "Etag":r.headers['Etag']}
		# with open(user_folder+"/"+filename, 'w') as f:
			# json.dump(new_data, f)
			
		try:
			if "profile_pic" in data:
				imageurl = data["profile_pic"]
				file_name = imageurl.split("/")[-1]
				img_folder = str(Path.home())+ "/.underthebar/temp/"
				if not os.path.exists(img_folder+file_name):
					response = requests.get(imageurl, stream=True)
					if response.status_code == 200:
						with open(img_folder+file_name, 'wb') as out_file:
							shutil.copyfileobj(response.raw, out_file)
					print("fetched profile pic", file_name)
				else:
					# If we already have the file, we'll "touch" it to reset its cache period
					Path(os.path.join(img_folder, file_name)).touch()
					print("touched: "+file_name)
		except:	
			pass
			
		return data
	elif r.status_code == 304:
		return 304

#
# CLI to find 10x "dead" accounts to help trim follow list.
#
def find_dead_follows():
	print("searching for dead accounts you follow")
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	with open(user_folder+"/"+"following.json", 'r') as f:
		follows_data = json.load(f)
		print(len(follows_data["data"]), "users")
	with open(user_folder+"/"+"squad.json", 'r') as f:
		squad_data = json.load(f)
		
	import random
	shuffled = follows_data["data"].copy()
	random.shuffle(shuffled)
	print(len(shuffled),"users after shuffle")
	
	one_year_ago = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=365)
	#one_year_ago = now.replace(year = now.year-1)
	one_year_ago_string = one_year_ago.strftime("%Y-%m-%dT%H:%M:%SZ")
	print("the cut off: ", one_year_ago_string)
	
	dead_follows = []
	for x in range(min(100,len(shuffled))):#len(shuffled)):#2000):
		
		user_name = shuffled[x]
		# If in our squad skip them obviously
		if user_name in squad_data["data"].keys():
			print(x, user_name,"in squad")
			continue
		try:
			user_json = feed_workouts_paged(0, shuffled[x], True)
			user_date = user_json["data"]["workouts"][0]["created_at"]
		except:
			print(x, user_name, "error???")
			continue
		
		if user_date < one_year_ago_string:
			dead_follows.append([user_name,user_date])
			print(x, user_name, user_date, " <<<<<")
		else:
			print(x, user_name, user_date)
		
		if len(dead_follows) > 19:
			break
		
		#for key in user_json["data"]["workouts"][0].keys():
		#	print(key)

	for item in dead_follows:
		print(item)
	

#	
# Likes, or unlikes, a workout with the given id	
#
def like_workout(workout_id, like_it):
	print("like the workout", workout_id, like_it)
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	
	url = "https://api.hevyapp.com/workout/like/"+workout_id
	if not like_it:
		url = "https://api.hevyapp.com/workout/unlike/"+workout_id
	
	s = requests.Session()	
	r = s.post(url, headers=headers)
	
	return r.status_code

#
# Likes a comment
#
def like_comment(comment_id):
	print("like the comment", comment_id)
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	
	url = "https://api.hevyapp.com/workout_comment/like/"+comment_id
	
	s = requests.Session()	
	r = s.post(url, headers=headers)
	
	return r.status_code
#
# Downloads a comment thread
#
def get_comments(workout_id):
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	comments_url = "https://api.hevyapp.com/workout_comments/" + workout_id
	#filename = to_update + ".json"

	# Create headers to be used
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	# Now finally do the request for the comment thread. 
	s = requests.Session()
	r = s.get(comments_url, headers=headers)
	print(r.status_code)
	if r.status_code == 200:
		data = r.json()
		
		#print(data)
			
		return data
	elif r.status_code == 304:
		return 304

#
# Post a comment
#
def post_comment(workout_id, comment_text, reply_to_id=None):
		
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	url = "https://api.hevyapp.com/workout_comment"
	the_json = {"workoutId":workout_id, "comment": comment_text}
	if reply_to_id:
		the_json["replyingToCommentId"] = reply_to_id

	
	s = requests.Session()	
	r = s.post(url, json=the_json, headers=headers)
	print("attempted...",r.status_code)
	
	return r.status_code
	
#
# Follow a user or unfollow them
#
def follow_user(username, to_follow):
	if to_follow:
		print("Following user:", username)
	else:
		print("Unfollowing user:", username)
		
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	url = "https://api.hevyapp.com/follow"
	the_json = {"username":username}
	if not to_follow:
		url = "https://api.hevyapp.com/unfollow"
	
	s = requests.Session()	
	r = s.post(url, json=the_json, headers=headers)
	print("attempted...",r.status_code)
	
	return r.status_code

#
# Search for users
#
def search_user(username):
	print("searching for user: ", username)
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	url = "https://api.hevyapp.com/users/" + username
	
	s = requests.Session()	
	r = s.get(url, headers=headers)
	print("attempted...",r.status_code)
	
	return r.json(), r.status_code
	
#
# List of friends, cli only atm
#	
def friends():
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	if os.path.exists(user_folder+"/account.json"):	
		with open(user_folder+"/account.json", 'r') as file:
			account_data = json.load(file)
	else:
		return 403
	
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	# FOLLOWING DATA
	url = "https://api.hevyapp.com/following/" + account_data["data"]["username"]	
	s = requests.Session()	
	r = s.get(url, headers=headers)	
	following_data = r.json()
	following = []
	for datum in following_data:
		following.append(datum['username'])
	# Do Delta Assessment
	following_data = {}
	new_following_data = {"data":following,"added":[],"removed":[]}
	if os.path.exists(user_folder+"/following.json"):	
		with open(user_folder+"/following.json", 'r') as file:
			following_data = json.load(file)
	else:
		following_data = {"data":[],"added":[],"removed":[]}
	for user in new_following_data["data"]:
		if user not in following_data["data"]:
			new_following_data["added"].append(user)
	for user in following_data["data"]:
		if user not in new_following_data["data"]:
			new_following_data["removed"].append(user)
	# Write the file
	with open(user_folder+"/"+"following.json", 'w') as f:
		json.dump(new_following_data, f, indent=4)
			
	# FOLLOWER DATA
	url = "https://api.hevyapp.com/followers/" + account_data["data"]["username"]	
	r = s.get(url, headers=headers)	
	followers_data = r.json()
	follower = []
	for datum in followers_data:
		follower.append(datum['username'])
	# Do Delta Assessment
	follower_data = {}
	new_follower_data = {"data":follower,"added":[],"removed":[]}
	if os.path.exists(user_folder+"/follower.json"):	
		with open(user_folder+"/follower.json", 'r') as file:
			follower_data = json.load(file)
	else:
		follower_data = {"data":[],"added":[],"removed":[]}
	for user in new_follower_data["data"]:
		if user not in follower_data["data"]:
			new_follower_data["added"].append(user)
	for user in follower_data["data"]:
		if user not in new_follower_data["data"]:
			new_follower_data["removed"].append(user)
	# Write the file
	with open(user_folder+"/"+"follower.json", 'w') as f:
		json.dump(new_follower_data, f, indent=4)
	
	mutual_friend = []
	follow_only = []
	not_follow = []
	for follow in following:
		if follow in follower:
			mutual_friend.append(follow)
		else:
			follow_only.append(follow)
	for follow in follower:
		if follow not in following:
			not_follow.append(follow)
			
	#print("Mutual Friends:")
	#print(mutual_friend)
	print("\nYou Folllow:")
	print(follow_only)
	print("Otherwise you have",len(mutual_friend),"mutual friends, and",len(not_follow),"that just follow you.")
	#print("\nFollowing You:")
	#print(not_follow)

#
# List of users actively liking your last 10 workouts
#	
def cheer_squad():
	# Make sure user is logged in, have their folder, and auth-token
	user_data = is_logged_in()
	if user_data[0] == False:
		return 403
	user_folder = user_data[1]
	auth_token = user_data[2]
	
	# Make the headers
	headers = BASIC_HEADERS.copy()
	#headers["auth-token"] = auth_token # update for hevy api change
	headers["Authorization"] = "Bearer "+auth_token	
	
	# Find each workout json file	
	workouts = []	
	for userfile in sorted(os.listdir(user_folder+"/workouts"), reverse=True):
		match_user_file = re.search('workout'+'_(....-..-..)_(.+).json',userfile)
		if match_user_file:
			workout_date=match_user_file.group(1)
			workout_id=match_user_file.group(2)
			#print("Found workout file for:",workout_date,workout_id,", in file",userfile)
			with open(user_folder+"/workouts/"+userfile, 'r') as file:
				raw_data = json.load(file)
				workouts.append(raw_data["id"])
			
			if len(workouts)>=10:
				break
		
	#print(len(workouts),"workout data files to process")
	
	# Find the likes for each workout
	the_squad = []
	the_squad_score = {}
	the_squad_following = {}
	s = requests.Session()
	for workout_id in workouts:
		url = "https://api.hevyapp.com/workout_likes/" + workout_id	
		r = s.get(url, headers=headers)	
		likes_data = r.json()
		for like_element in likes_data:
			username = like_element["username"]
			the_squad_following[username] = like_element["following_status"]
			if username not in the_squad:
				the_squad.append(username)
				the_squad_score[username] = 1
			else:
				the_squad_score[username] += 1
				
	print(len(the_squad), "members in your squad.", sum(the_squad_score.values()), "likes over 10 workouts.")
	sorted_squad = dict(sorted(the_squad_score.items(), key=lambda item: (item[1],item[0]), reverse=True))
	#for squad_member in sorted_squad.keys():
	#	print(" - ", squad_member, the_squad_score[squad_member])
		
	# Do Delta Assessment and write file
	squad_data = {}
	new_squad_data = {"data":sorted_squad,"following_data":the_squad_following, "added":[],"removed":[]}
	if os.path.exists(user_folder+"/squad.json"):	
		with open(user_folder+"/squad.json", 'r') as file:
			squad_data = json.load(file)
	else:
		squad_data = {"data":{},"added":[],"removed":[]}
	for user in new_squad_data["data"].keys():
		if user not in squad_data["data"].keys():
			new_squad_data["added"].append(user)
	for user in squad_data["data"].keys():
		if user not in new_squad_data["data"].keys():
			new_squad_data["removed"].append(user)
	# Write the file
	with open(user_folder+"/"+"squad.json", 'w') as f:
		json.dump(new_squad_data, f, indent=4)
		

if __name__ == "__main__":
	#print(login_cli())
	#temp_login()
	#is_logged_in()
	#cookie_login()
	#print("updating account",update_generic("account"))
	#print("updating user_preferences",update_generic("user_preferences"))
	#print("updating workout_count",update_generic("workout_count"))
	#print("updating set_personal_records",update_generic("set_personal_records"))
	#print("updating user_subscription",update_generic("user_subscription"))
	#print(is_logged_in())
	#friends()
	#cheer_squad()
	#update_generic("suggested_users")
	find_dead_follows()

