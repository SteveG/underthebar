#!/usr/bin/env python3
"""Under the Bar - Body Part Cumulative SETS

This file provides a plot of cumulative repetitions for each relevant lift. Based on Body part reps.
"""

import json
import os
import re
import matplotlib.pyplot as plt
import datetime as dt
from dateutil.relativedelta import relativedelta
from collections import Counter

from pathlib import Path
# INIT



#
# Based on cumulative reps graph as starting point
#





def generate_options_bodypart_sets():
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
	
	exercises_available = {}
	# add the all body parts option
	filename = user_folder+'/plot_bodypartsets_All.svg'
	exists = os.path.exists(filename)
	exercises_available["--All--"] = exists
	filename12 = user_folder+'/plot_bodypartsets_All12months.svg'
	exists12 = os.path.exists(filename12)
	exercises_available["--All-- (12 months)"] = exists12
	filenameweek = user_folder+'/plot_bodypartsets_Allweekly.svg'
	existsweek = os.path.exists(filenameweek)
	exercises_available["--All-- (weekly)"] = existsweek
	filenameweekprop = user_folder+'/plot_bodypartsets_Allweeklyprop.svg'
	existsweekprop = os.path.exists(filenameweekprop)
	exercises_available["--All-- (weekly prop)"] = existsweekprop
	
	# For public API exercise info is stored separately so need to load that the first time each exercise is touched
	exercises_loaded = {}
	
	for user_file in user_files:
		f = open(workouts_folder+"/"+user_file)
		workout_data = json.load(f)
		
		for set_group in workout_data['exercises']:

			# public API exercise access
			exercise_id = set_group["exercise_template_id"]
			if exercise_id not in exercises_loaded.keys():
				with open(exercises_folder+"/exercise_"+exercise_id+".json", encoding="utf-8") as f: exercises_loaded[exercise_id] = json.load(f)
			set_group["exercise_type"] = exercises_loaded[exercise_id]["type"]
			set_group["muscle_group"] = exercises_loaded[exercise_id]["primary_muscle_group"]
			set_group["other_muscles"] = exercises_loaded[exercise_id]["secondary_muscle_groups"]

			if 1: #set_group["exercise_type"] == "weight_reps" or set_group["exercise_type"] == "reps_only" or set_group["exercise_type"] == "bodyweight_reps" or set_group["exercise_type"] == "distance_duration" or set_group["exercise_type"] == "duration":
				#exercises_available[set_group["title"]] = set_group["exercise_template_id"]
				
				primary_bodypart = set_group["muscle_group"]
				filename = user_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', primary_bodypart)+'.svg'
				exists = os.path.exists(filename)
				exercises_available[primary_bodypart] = exists
				
				# add another version for just the last 12 months
				filename12 = user_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', primary_bodypart)+'12months.svg'
				exists12 = os.path.exists(filename12)
				exercises_available[primary_bodypart+" (12 months)"] = exists12
				
				# add another version for weekly values
				filenameweek = user_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', primary_bodypart)+'weekly.svg'
				existsweek = os.path.exists(filenameweek)
				exercises_available[primary_bodypart+" (weekly)"] = existsweek
				
				for bp in set_group["other_muscles"]:
					filename = user_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', bp)+'.svg'
					exists = os.path.exists(filename)
					exercises_available[bp] = exists
					
					# add another version for just the last 12 months
					filename12 = user_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', bp)+'12months.svg'
					exists12 = os.path.exists(filename12)
					exercises_available[bp+" (12 months)"] = exists12
					
					# add another version for weekly values
					filenameweek = user_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', bp)+'weekly.svg'
					existsweek = os.path.exists(filenameweek)
					exercises_available[bp+" (weekly)"] = existsweek
				
				#print(set_group["title"],exists,filename)
			else:
				print(set_group["exercise_type"])

	
	return exercises_available









def generate_plot_bodypart_sets(the_exercise, width, height):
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

	their_user_id = session_data["user-id"]
	
	#
	# This bit is for limiting to the last 12 months
	#
	timelimit = False
	cal_start_date = None
	weekly = False
	if the_exercise.endswith(" (12 months)"):
		timelimit = True
		cal_start_date = (dt.datetime.now().astimezone()-relativedelta(years=1)).strftime("%Y-%m-%d")
		the_exercise = the_exercise[:-12]
	if the_exercise.endswith(" (weekly)"):
		weekly = True
		timelimit = True
		cal_start_date = (dt.datetime.now().astimezone()-relativedelta(years=1)).strftime("%Y-%m-%d")
		the_exercise = the_exercise[:-9]
	if the_exercise.endswith(" (weekly prop)"):
		weekly = True
		timelimit = True
		cal_start_date = (dt.datetime.now().astimezone()-relativedelta(years=1)).strftime("%Y-%m-%d")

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
	
	# For public API exercise info is stored separately so need to load that the first time each exercise is touched
	exercises_loaded = {}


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

			# public API exercise access
			exercise_id = set_group["exercise_template_id"]
			if exercise_id not in exercises_loaded.keys():
				with open(exercises_folder+"/exercise_"+exercise_id+".json", encoding="utf-8") as f: exercises_loaded[exercise_id] = json.load(f)
			set_group["exercise_type"] = exercises_loaded[exercise_id]["type"]
			set_group["muscle_group"] = exercises_loaded[exercise_id]["primary_muscle_group"]
			set_group["other_muscles"] = exercises_loaded[exercise_id]["secondary_muscle_groups"]


			if set_group["muscle_group"] == the_exercise:
				relevant_set_groups.append(set_group)
			elif the_exercise in set_group["other_muscles"] or the_exercise[0:7]=="--All--":
				relevant_set_groups.append(set_group)
			
		if len(relevant_set_groups)>0:
			exercise_to_track_workouts[workout_date] = relevant_set_groups
	print(len(exercise_to_track_workouts.keys()),"relevant user workouts to process")


	# Go through each set group of each workout to find total reps for the workout
	exercise_to_track_data = {}
	exercise_to_track_data_secondary = {}
	exercise_to_track_data_month = {}
	exercise_to_track_data_month_secondary = {}
	
	#proportional stuff
	bodypart_track_data_month = {}
	bodypart_counter = Counter()
	
	
	for workout_date in exercise_to_track_workouts.keys():
		repcount = 0
		repcount_secondary = 0
		workout_bodypart_counter = Counter()
		
		for set_group in exercise_to_track_workouts[workout_date]:
			for workout_set in set_group['sets']:
				reps = workout_set["reps"]
				if reps == None:
					reps = 1
				
				if set_group["muscle_group"] == the_exercise:
					repcount += 1
				elif the_exercise in set_group["other_muscles"] or the_exercise[0:7]=="--All--":
					repcount_secondary += 1
					bodypart_counter.update({set_group["muscle_group"]:1})
					workout_bodypart_counter.update({set_group["muscle_group"]:1})
		#print("workout:",workout_date,repmax1,repmax3,repmax5,repmax10)
		exercise_to_track_data[workout_date]=repcount
		exercise_to_track_data_secondary[workout_date]=repcount_secondary
		
		
		# week totals
		#workout_week = dt.datetime.fromtimestamp(workout_date, dt.timezone.utc)
		workout_week = dt.datetime.fromisoformat(workout_date).astimezone()
		workout_week = (workout_week - dt.timedelta(days=(workout_week.isoweekday()%7))).date()
		if workout_week in exercise_to_track_data_month.keys():
			exercise_to_track_data_month[workout_week] += repcount
			exercise_to_track_data_month_secondary[workout_week] += repcount_secondary
			bodypart_track_data_month[workout_week].update(workout_bodypart_counter)
		else:
			exercise_to_track_data_month[workout_week] = repcount
			exercise_to_track_data_month_secondary[workout_week] = repcount_secondary
			bodypart_track_data_month[workout_week] = workout_bodypart_counter

	#sys.exit()
	# Now re go through each workout in consecutive order to build cumulative chart
	repcount_data = []
	repcount_dates = []
	barchart_dates = []
	barchart_data = []
	barchart_data_secondary = []
	count_reps = 0
	for workout_key in sorted(exercise_to_track_data.keys()):
		count_reps += exercise_to_track_data[workout_key]
		repcount_data.append(count_reps)
		repcount_dates.append(workout_key)
		barchart_dates.append(workout_key)
		barchart_data.append(exercise_to_track_data[workout_key])
		barchart_data_secondary.append(exercise_to_track_data_secondary[workout_key])

	#proportional stuff
	#print(bodypart_counter)
	bodypart_list = sorted(list(bodypart_counter))
	bodypart_arrays = []
	for x in range(len(bodypart_list)):
		bodypart_arrays.append([])	
	#print(bodypart_list)

	# do it for the weeks
	monthchart_dates = []
	monthchart_data = []
	monthchart_data_secondary = []
	for month_key in sorted(exercise_to_track_data_month.keys()):
		monthchart_dates.append(month_key)
		monthchart_data.append(exercise_to_track_data_month[month_key])
		monthchart_data_secondary.append(exercise_to_track_data_month_secondary[month_key])

		#proportional stuff
		sumbody = 0
		for x in range(len(bodypart_list)):
			#bodypart_arrays[x].append(bodypart_track_data_month[month_key][bodypart_list[x]])
			#print(bodypart_track_data_month[month_key][bodypart_list[x]])
			sumbody += bodypart_track_data_month[month_key][bodypart_list[x]]
			if the_exercise == "--All-- (weekly prop)":
				#proportionate 
				if bodypart_track_data_month[month_key].total() == 0:
					bodypart_arrays[x].append(0)
				else:
					proportion = float(bodypart_track_data_month[month_key][bodypart_list[x]]) / float(bodypart_track_data_month[month_key].total())
					bodypart_arrays[x].append(proportion)
			else:
				bodypart_arrays[x].append(bodypart_track_data_month[month_key][bodypart_list[x]])	
		print(monthchart_data[-1],sumbody)
		
		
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
	#ax2 = ax1.twinx()

	#ax1.step(x_repcount, repcount_data, where='post', label='Reps', alpha=0.8)
	#ax1.text(x_repcount[-1], repcount_data[-1], repcount_data[-1],fontsize=7,alpha=0.5)

	if the_exercise == "--All-- (weekly prop)":
		#bodypart stuff
		barbottom = [0] * len(bodypart_arrays[0])
		
		for x in range(len(bodypart_list)):
			print("lengths",len(barbottom), len(bodypart_arrays[x]))
			ax1.bar(monthchart_dates,bodypart_arrays[x],width=6,align='edge',bottom=barbottom,label=bodypart_list[x])
			c=[]
			for y in range(len(bodypart_arrays[0])):
				c.append(barbottom[y]+bodypart_arrays[x][y])
			barbottom = c
	#		if x==0:
	#			ax2.bar(monthchart_dates,bodypart_arrays[x],width=25,align='edge',label=bodypart_list[x])
	#		else:
	#			ax2.bar(monthchart_dates,bodypart_arrays[x],width=25,align='edge',bottom=bodypart_arrays[x-1],label=bodypart_list[x])
		#ax2.legend(loc='upper left')
		handles, labels = ax1.get_legend_handles_labels()
		ax1.legend(reversed(handles), reversed(labels), loc='upper left')

	elif weekly:
		ax1.bar(monthchart_dates,monthchart_data_secondary,alpha=0.5,bottom=monthchart_data, width=6,align='edge', label='Secondary')
		ax1.bar(monthchart_dates,monthchart_data,alpha=0.5,width=6,align='edge', label='Primary')
		ax1.legend(loc='lower right')
	else:
		ax1.bar(x_barchart,barchart_data_secondary,alpha=0.5,width=2, bottom=barchart_data, label='Secondary')
		ax1.bar(x_barchart,barchart_data,alpha=0.5,width=2, label='Primary')
		ax1.legend(loc='lower right')
	

	#Plot formatting
	
	plt.title(the_exercise.capitalize()+' Workout Sets')
	if timelimit and not weekly:
		plt.title(the_exercise.capitalize()+' Workout Sets (12 months)')
	elif the_exercise == "--All-- (weekly prop)":
		plt.title("All Workout Sets (weekly proportional)")
	elif weekly:
		plt.title(the_exercise.capitalize()+' Weekly Sets (12 months)')
	ax1.set_xlabel("Generated "+str(dt.datetime.now())[:16], fontsize=8)
	ax1.yaxis.tick_right()
	ax1.yaxis.set_ticks_position('both')
	fig1 = plt.gcf()
	size=fig1.get_size_inches()
	#fig1.set_size_inches(size[0]*2.5,size[1]*2)
	#fig1.set_size_inches(1600/fig1.dpi,1024/fig.dpi)
	fig.set_size_inches(width/fig1.dpi,height/fig.dpi)
	plt.tight_layout(pad=0.5)
	#plt.show()

	# Write to a folder change png to svg if want that
	export_folder = user_folder
	if timelimit and not weekly:
		fig1.savefig(export_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', the_exercise)+'12months.svg', dpi=100)
	elif the_exercise == "--All-- (weekly prop)":
		fig1.savefig(export_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', the_exercise)+'.svg', dpi=100)
	elif weekly:
		fig1.savefig(export_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', the_exercise)+'weekly.svg', dpi=100)
	else:
		fig1.savefig(export_folder+'/plot_bodypartsets_'+re.sub(r'\W+', '', the_exercise)+'.svg', dpi=100)
	
	plt.close()


