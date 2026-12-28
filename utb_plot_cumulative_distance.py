#!/usr/bin/env python3
"""Under the Bar - Plot Cumulative Distance

This file provides a plot of cumulative distance for distance/time exercises.

Currently includes pace but not sure if this only works reasonable well because of my slow pace and short distances.
"""

import json
import os
import re
import matplotlib.pyplot as plt
import datetime as dt
from dateutil.relativedelta import relativedelta

from pathlib import Path
# INIT









def generate_options_cumulative_distance():
	# return every weight_reps type exercise ever completed by user
	home_folder = str(Path.home())
	utb_folder = home_folder + "/.underthebar"
	session_data = {}
	if os.path.exists(utb_folder+"/session.json"):	
		with open(utb_folder+"/session.json", 'r') as file:
			session_data = json.load(file)
	else:
		return 403
	user_folder = utb_folder + "/user_" + session_data["user-id"]	
	workouts_folder = user_folder + "/workouts"
	exercises_folder = user_folder + "/exercises"
	
	# Find each workout json file	
	user_files = []	
	for userfile in sorted(os.listdir(workouts_folder), reverse=True):
		match_user_file = re.search('workout'+'_(....-..-..)_(.+).json',userfile)
		if match_user_file:
			workout_date=match_user_file.group(1)
			workout_id=match_user_file.group(2)
			#print("Found workout file for:",workout_date,workout_id,", in file",userfile)
			user_files.append(userfile)
			
			
	print(len(user_files),"user data files to process")
	
	# For public API exercise info is stored separately so need to load that the first time each exercise is touched
	exercises_loaded = {}
	
	exercises_available = {}
	for user_file in user_files:
		f = open(workouts_folder+"/"+user_file)
		workout_data = json.load(f)
		
		for set_group in workout_data['exercises']:

			# public API exercise access
			exercise_id = set_group["exercise_template_id"]
			if exercise_id not in exercises_loaded.keys():
				with open(exercises_folder+"/exercise_"+exercise_id+".json", encoding="utf-8") as f: exercises_loaded[exercise_id] = json.load(f)
			set_group["exercise_type"] = exercises_loaded[exercise_id]["type"]

			if set_group["exercise_type"] == "distance_duration":
				#exercises_available[set_group["title"]] = set_group["exercise_template_id"]
				
				#fig1.savefig(export_folder+'/plot_cumulativereps_'+re.sub(r'\W+', '', exercises_to_plot[exercise_to_plot])+'.png', dpi=100)
				#fig1.savefig(export_folder+'/plot_repmax_'+re.sub(r'\W+', '', exercises_to_plot[exercise_to_plot])+'.svg', dpi=100)
				filename = user_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', set_group["title"])+'.svg'
				exists = os.path.exists(filename)
				exercises_available[set_group["title"]] = exists
				
				#
				# add another version for just the last 12 months
				#
				filename12 = user_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', set_group["title"])+'12months.svg'
				exists12 = os.path.exists(filename12)
				exercises_available[set_group["title"]+" (12 months)"] = exists12
				
				#
				# add another version for monthly totals
				#
				filenamemonthly = user_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', set_group["title"])+'monthly.svg'
				existsmonthly = os.path.exists(filenamemonthly)
				exercises_available[set_group["title"]+" (monthly)"] = existsmonthly
				
				#
				# add another version for weekly totals
				#
				filenameweekly = user_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', set_group["title"])+'weekly.svg'
				existsweekly = os.path.exists(filenameweekly)
				exercises_available[set_group["title"]+" (weekly)"] = existsweekly
				
				#print(set_group["title"],exists,filename)

	
	return exercises_available









def generate_plot_cumulative_distance(the_exercise, width, height):
	home_folder = str(Path.home())
	utb_folder = home_folder + "/.underthebar"
	session_data = {}
	if os.path.exists(utb_folder+"/session.json"):	
		with open(utb_folder+"/session.json", 'r') as file:
			session_data = json.load(file)
	else:
		return 403
	user_folder = utb_folder + "/user_" + session_data["user-id"]	
	workouts_folder = user_folder + "/workouts"

	their_user_id = session_data["user-id"]

	#
	# This bit is for limiting to the last 12 months
	#
	timelimit = False
	cal_start_date = None
	if the_exercise.endswith(" (12 months)"):
		timelimit = True
		cal_start_date = (dt.datetime.now().astimezone()-relativedelta(years=1)).strftime("%Y-%m-%d")
		cal_start_date = dt.datetime.now().astimezone()-relativedelta(years=1)
		cal_start_date = (cal_start_date - dt.timedelta(days=(cal_start_date.isoweekday()%7))).strftime("%Y-%m-%d") # make same starting point as weekly plot
		the_exercise = the_exercise[:-12]
		
	#
	# This bit is for monthly totals
	#
	monthly = False
	if the_exercise.endswith(" (monthly)"):
		monthly = True
		the_exercise = the_exercise[:-10]
	
	#
	# This bit is for weekly totals
	#
	weekly = False
	if the_exercise.endswith(" (weekly)"):
		weekly = True
		the_exercise = the_exercise[:-9]
		timelimit = True
		#cal_start_date = (dt.datetime.now().astimezone()-relativedelta(years=1)).strftime("%Y-%m-%d")
		#cal_start_date = (cal_start_date - dt.timedelta(days=(cal_start_date.isoweekday()%7))).strftime("%Y-%m-%d")
		cal_start_date = dt.datetime.now().astimezone()-relativedelta(years=1)
		cal_start_date = (cal_start_date - dt.timedelta(days=(cal_start_date.isoweekday()%7))).strftime("%Y-%m-%d")

	# Find each workout json file	
	user_files = []	
	for userfile in sorted(os.listdir(workouts_folder), reverse=True):
		match_user_file = re.search('workout'+'_(....-..-..)_(.+).json',userfile)
		if match_user_file:
			workout_date=match_user_file.group(1)
			workout_id=match_user_file.group(2)
			#print("Found workout file for:",workout_date,workout_id,", in file",userfile)
			user_files.append(userfile)
			
			# Break if we're limiting to the last 12 months
			if timelimit and workout_date < cal_start_date:
				break
	print(len(user_files),"user data files to process")


	# Process each workout file to get each relevant exercise work out and set group
	exercise_to_track_setgroups = []
	exercise_to_track_dates = []
	exercise_to_track_workouts = {}
	for user_file in user_files:
		f = open(workouts_folder+"/"+user_file)
		workout_data = json.load(f)
		
		#parent_data = {}
		workout_date = workout_data['start_time']
		
		relevant_set_groups = []
		for set_group in workout_data['exercises']:
			if set_group["title"] == the_exercise:
				relevant_set_groups.append(set_group)
			
		if len(relevant_set_groups)>0:
			exercise_to_track_workouts[workout_date] = relevant_set_groups
	print(len(exercise_to_track_workouts.keys()),"relevant user workouts to process")


	# Go through each set group of each workout to find total reps for the workout
	exercise_to_track_data = {}
	exercise_to_track_data_month = {}
	exercise_to_track_pace_data = {}
	for workout_date in exercise_to_track_workouts.keys():
		repcount = 0
		bestpace = 1000
		
		for set_group in exercise_to_track_workouts[workout_date]:
			for workout_set in set_group['sets']:
				reps = round(workout_set["distance_meters"] / 1000 , 2)
				pace = round((workout_set["duration_seconds"] / 60) / reps, 2)
				if bestpace > pace:
					bestpace = pace
				#print("pace:",pace)
				repcount += reps
		#print("workout:",workout_date,repmax1,repmax3,repmax5,repmax10)
		exercise_to_track_data[workout_date]=repcount
		exercise_to_track_pace_data[workout_date]=bestpace

		if monthly:
			# month totals
			#workout_month = dt.datetime.fromtimestamp(workout_date, dt.timezone.utc)
			#workout_month = workout_month.astimezone()
			workout_month = dt.datetime.fromisoformat(workout_date).astimezone()
			workout_month = workout_month.replace(day=1).date()
			if workout_month in exercise_to_track_data_month.keys():
				exercise_to_track_data_month[workout_month] += repcount
				#bodypart_track_data_month[workout_month].update(workout_bodypart_counter)
			else:
				exercise_to_track_data_month[workout_month] = repcount
				#bodypart_track_data_month[workout_month] = workout_bodypart_counter
				
		if weekly:
			# month totals
			# week totals
			#workout_week = dt.datetime.fromtimestamp(workout_date, dt.timezone.utc)
			#workout_week = workout_week.astimezone()
			workout_week = dt.datetime.fromisoformat(workout_date).astimezone()
			workout_week = (workout_week - dt.timedelta(days=(workout_week.isoweekday()%7))).date()
			if workout_week in exercise_to_track_data_month.keys():
				exercise_to_track_data_month[workout_week] += repcount
			else:
				exercise_to_track_data_month[workout_week] = repcount

	#sys.exit()
	# Now re go through each workout in consecutive order to build cumulative chart
	repcount_data = []
	repcount_dates = []
	barchart_dates = []
	barchart_data = []
	pace_data = []
	count_reps = 0
	for workout_key in sorted(exercise_to_track_data.keys()):
		count_reps += exercise_to_track_data[workout_key]
		repcount_data.append(count_reps)
		repcount_dates.append(workout_key)
		barchart_dates.append(workout_key)
		barchart_data.append(exercise_to_track_data[workout_key])
		pace_data.append(exercise_to_track_pace_data[workout_key])


	# do it for the months
	if monthly or weekly:
		monthchart_dates = []
		monthchart_data = []
		for month_key in sorted(exercise_to_track_data_month.keys()):
			monthchart_dates.append(month_key)
			monthchart_data.append(exercise_to_track_data_month[month_key])


	#Create dates for each series x axis
	#x_repcount = [dt.datetime.fromtimestamp(d, dt.timezone.utc).date() for d in repcount_dates]
	x_repcount = [dt.datetime.fromisoformat(d).astimezone().date() for d in repcount_dates]
	#x_barchart = [dt.datetime.fromtimestamp(d, dt.timezone.utc).date() for d in barchart_dates]
	x_barchart = [dt.datetime.fromisoformat(d).astimezone().date() for d in barchart_dates]


	#Create plot
	plt.style.use('dark_background') # Can just comment out this line if don't want dark style.
	plt.rc('xtick', labelsize=8)
	plt.rc('ytick', labelsize=8)
	plt.rc('legend', fontsize=8) 
	fig, ax1 = plt.subplots()
	ax2 = ax1.twinx()

	ax1.step(x_repcount, repcount_data, where='post', label='Km', alpha=0.8)
	ax1.text(x_repcount[-1], repcount_data[-1], round(repcount_data[-1],2),fontsize=7,alpha=0.5)

	
	
	if monthly:
		ax2.bar(monthchart_dates,monthchart_data,alpha=0.5,width=25,align='edge', label='Km')
	elif weekly:
		ax2.bar(monthchart_dates,monthchart_data,alpha=0.5,width=6,align='edge', label='Km')
		timelimit = False
	else:
		ax2.bar(x_barchart,barchart_data,alpha=0.5,width=2, label='Km')
		ax2.plot(x_barchart,pace_data,alpha=0.8, label='Min/Km')
	# custom minor tick
	#ax2.set_yticks([1.1, 2, 2.5], ["fish","fish","fish"], minor=True)
	#ax2.tick_params(which='minor', length=5, width=2, direction='in')

	#Plot formatting
	ax2.legend(loc='lower right')
	plt.title(the_exercise+' Cumulative Distance')
	ax1.set_xlabel("Generated "+str(dt.datetime.now())[:16], fontsize=8)
	fig1 = plt.gcf()
	size=fig1.get_size_inches()
	#fig1.set_size_inches(size[0]*2.5,size[1]*2)
	#fig1.set_size_inches(1600/fig1.dpi,1024/fig.dpi)
	fig.set_size_inches(width/fig1.dpi,height/fig.dpi)
	plt.tight_layout(pad=0.5)
	#plt.show()

	# Write to a folder change png to svg if want that
	export_folder = user_folder
	if timelimit:
		fig1.savefig(export_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', the_exercise)+'12months.svg', dpi=100)
	elif monthly:
		fig1.savefig(export_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', the_exercise)+'monthly.svg', dpi=100)
	elif weekly:
		fig1.savefig(export_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', the_exercise)+'weekly.svg', dpi=100)
	else:
		fig1.savefig(export_folder+'/plot_cumulativedist_'+re.sub(r'\W+', '', the_exercise)+'.svg', dpi=100)

	# was a warning about having lots of plots open, does this remove?
	plt.close()
