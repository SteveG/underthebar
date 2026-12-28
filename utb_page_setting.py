#!/usr/bin/env python3
"""Under the Bar - Settings Page

This file provides the settings page for application, currently mainly provides routines to fetch API data.
"""

import sys
import json
import os
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QGridLayout,
    QWidget,
)
from PySide6.QtGui import QPalette, QColor
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtCore import Slot, Signal, QObject, QThreadPool, QRunnable

import hevy_api	
import hevy_public_api
#import strava_api
import utb_prs
import requests

from __version__ import __version__

#
# This view provides means to adjust settings and/or interact with the Hevy API
#		
class Setting(QWidget):

	def __init__(self, color):
		super(Setting, self).__init__()
		home_folder = str(Path.home())
		utb_folder = home_folder + "/.underthebar"
		self.script_folder = os.path.split(os.path.abspath(__file__))[0]
		
		
		session_data = {}
		if os.path.exists(utb_folder+"/session.json"):	
			with open(utb_folder+"/session.json", 'r') as file:
				session_data = json.load(file)
		else:
			return 403
		user_folder = utb_folder + "/user_" + session_data["user-id"]	
		if not os.path.exists(user_folder):
			os.makedirs(user_folder)
			os.makedirs(user_folder+"/workouts")
			os.makedirs(user_folder+"/routines")
		
		self.user_folder = utb_folder + "/user_" + session_data["user-id"]	
		
#		account_data = None
#		if os.path.exists(user_folder+"/account.json"):	
#			with open(user_folder+"/account.json", 'r') as file:
#				account_data = json.load(file)
		workoutcount_data = None
		if os.path.exists(user_folder+"/workout_count.json"):	
			with open(user_folder+"/workout_count.json", 'r') as file:
				workoutcount_data = json.load(file)
		else:
			workoutcount_data = {"data": {"workout_count": 0}}
		
		pagelayout = QVBoxLayout()
		toplayout = QHBoxLayout()
		pagelayout.addLayout(toplayout)
		pagelayout.addStretch()

		toplayout.addStretch()
	
	
		detailslayout = QVBoxLayout()
		#detailslayout.addWidget(QLabel("Details"))
		detailsgrid = QGridLayout()
		
		
		
		#self.apiCallable = ["account","body_measurements","user_preferences","user_subscription","workout_count",] #"set_personal_records",
		self.apiCallable = ["user_info","workout_count",]
		self.apiCallable_dict = {}
		self.apiCallable_button = []
		self.apiCallable_stateLabel = []
		for btnID in range(len(self.apiCallable)):
			self.apiCallable_dict[self.apiCallable[btnID]] = btnID
		
			thelabel = QLabel(self.apiCallable[btnID])
			thelabel.setFixedWidth(200)
			detailsgrid.addWidget(thelabel, btnID,0)
		
			btn = QPushButton()

			btn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
			btn.setIconSize(QSize(24,24))

			btn.clicked.connect(lambda *args, x=btnID: self.update_button_pushed(x))
			self.apiCallable_button.append(btn)
			detailsgrid.addWidget(btn,btnID,1)
			
			stateLabel = QLabel()
			stateLabel.setFixedWidth(200)
			self.apiCallable_stateLabel.append(stateLabel)
			detailsgrid.addWidget(stateLabel,btnID,2)
		
		detailslayout.addLayout(detailsgrid)
			
		workoutSyncLabel = QLabel("\nWorkout Synchronisation")
		detailslayout.addWidget(workoutSyncLabel)
		localWorkoutCount = len(os.listdir(user_folder+"/workouts"))-1
		workoutsyncgrid = QGridLayout()
		self.localworkoutsLabel = QLabel("Local Workouts: "+str(localWorkoutCount))
		detailslayout.addWidget(self.localworkoutsLabel)#,0,0)
		self.remoteworkoutsLabel = QLabel("Remote Workouts: "+str(workoutcount_data["data"]["workout_count"]))
		detailslayout.addWidget(self.remoteworkoutsLabel)#,0,2)
		
		#Batch download
		workouts_batch_label = QLabel("workouts")
		workouts_batch_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(workouts_batch_label, 1,0)
		self.workoutsyncbtn = QPushButton()
		self.workoutsyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.workoutsyncbtn.setIconSize(QSize(24,24))
		#self.workoutsyncbtn.clicked.connect(self.batch_button_pushed)
		self.workoutsyncbtn.clicked.connect(lambda *args, x="workouts": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.workoutsyncbtn,1,1)
		self.workoutsyncstateLabel = QLabel("Use for bulk downloads, dumb download of all workouts")
		self.workoutsyncstateLabel.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.workoutsyncstateLabel,1,2)
		
		#Workout Sync Batch download
		workouts_sync_batch_label = QLabel("workout_events")
		workouts_sync_batch_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(workouts_sync_batch_label, 2,0)
		self.workoutsyncbatchbtn = QPushButton()
		self.workoutsyncbatchbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.workoutsyncbatchbtn.setIconSize(QSize(24,24))
		#self.workoutsyncbatchbtn.clicked.connect(self.batch_button_pushed)
		self.workoutsyncbatchbtn.clicked.connect(lambda *args, x="workout_events": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.workoutsyncbatchbtn,2,1)
		self.workoutsyncbatchstateLabel = QLabel("Use for latest updates to workouts")
		self.workoutsyncbatchstateLabel.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.workoutsyncbatchstateLabel,2,2)


		#Routines Batch download
		routines_batch_label = QLabel("routines")
		routines_batch_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(routines_batch_label, 3,0)
		self.routinesyncbtn = QPushButton()
		self.routinesyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.routinesyncbtn.setIconSize(QSize(24,24))
		#self.workoutsyncbatchbtn.clicked.connect(self.batch_button_pushed)
		self.routinesyncbtn.clicked.connect(lambda *args, x="routines": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.routinesyncbtn,3,1)
		self.routinesyncstateLabel = QLabel("Download all routines")
		self.routinesyncstateLabel.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.routinesyncstateLabel,3,2)
		
		#Exercise Templates Batch download
		exercises_batch_label = QLabel("exercise_templates")
		exercises_batch_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(exercises_batch_label, 4,0)
		self.exercisessyncbtn = QPushButton()
		self.exercisessyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.exercisessyncbtn.setIconSize(QSize(24,24))
		#self.workoutsyncbatchbtn.clicked.connect(self.batch_button_pushed)
		self.exercisessyncbtn.clicked.connect(lambda *args, x="exercise_templates": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.exercisessyncbtn,4,1)
		self.exercisessyncstateLabel = QLabel("Download all exercise templates")
		self.exercisessyncstateLabel.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.exercisessyncstateLabel,4,2)


		#Body Measurements Batch download
		bodymeasure_batch_label = QLabel("body_measurements")
		bodymeasure_batch_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(bodymeasure_batch_label, 5,0)
		self.bodymeasuresyncbtn = QPushButton()
		self.bodymeasuresyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.bodymeasuresyncbtn.setIconSize(QSize(24,24))
		#self.workoutsyncbatchbtn.clicked.connect(self.batch_button_pushed)
		self.bodymeasuresyncbtn.clicked.connect(lambda *args, x="body_measurements": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.bodymeasuresyncbtn,5,1)
		self.bodymeasuresyncstateLabel = QLabel("Download all body measurements")
		self.bodymeasuresyncstateLabel.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.bodymeasuresyncstateLabel,5,2)


		#Body Measurements Batch download
		bodymeasure1_batch_label = QLabel("body_measurements_1")
		bodymeasure1_batch_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(bodymeasure1_batch_label, 6,0)
		self.bodymeasure1syncbtn = QPushButton()
		self.bodymeasure1syncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.bodymeasure1syncbtn.setIconSize(QSize(24,24))
		#self.workoutsyncbatchbtn.clicked.connect(self.batch_button_pushed)
		self.bodymeasure1syncbtn.clicked.connect(lambda *args, x="body_measurements_1": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.bodymeasure1syncbtn,6,1)
		self.bodymeasure1syncstateLabel = QLabel("Download only last 10 body measurements")
		self.bodymeasure1syncstateLabel.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.bodymeasure1syncstateLabel,6,2)


		#Strava import
		strava_import_label = QLabel("strava import")
		strava_import_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(strava_import_label, 7,0)
		self.stravaimportbtn = QPushButton()
		self.stravaimportbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.stravaimportbtn.setIconSize(QSize(24,24))
		#self.stravaimportbtn.clicked.connect(self.batch_button_pushed)
		self.stravaimportbtn.clicked.connect(lambda *args, x="strava_import_batch": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.stravaimportbtn,7,1)
		self.stravaimportstateLabel = QLabel("Import most recent run/walk/hike/ride")
		self.stravaimportstateLabel.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.stravaimportstateLabel,7,2)

		self.stravaimportbtn.setEnabled(False)
		self.stravaimportstateLabel.setText("Disabled, not possible with public API.")
		
		# Check version button
		check_version_label = QLabel("check version")
		check_version_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(check_version_label, 8,0)
		self.check_version_btn = QPushButton()
		self.check_version_btn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.check_version_btn.setIconSize(QSize(24,24))
		self.check_version_btn.clicked.connect(lambda *args, x="check_version": self.batch_button_pushed(x))
		workoutsyncgrid.addWidget(self.check_version_btn,8,1)
		self.check_version_output_label = QLabel("Running: " + __version__ + "\nGithub Release: ")
		self.check_version_output_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(self.check_version_output_label,8,2)
		
		
		# Log out and quit button
		log_out_label = QLabel("Logout and Quit")
		log_out_label.setFixedWidth(200)
		workoutsyncgrid.addWidget(log_out_label, 9,0)
		self.log_out_button = QPushButton("Logout\nand Quit")
		self.log_out_button.clicked.connect(self.log_out_quit)
		workoutsyncgrid.addWidget(self.log_out_button,9,1)
		
		detailslayout.addLayout(workoutsyncgrid)
		#detailslayout.addStretch()
		toplayout.addLayout(detailslayout)
		toplayout.addStretch()

		self.setLayout(pagelayout)		
		
		self.pool = QThreadPool()
		self.pool.setMaxThreadCount(5)
		#print("Multithreading with maximum %d threads" % self.pool.maxThreadCount())
	
	def log_out_quit(self):
		print("Quitting...")
		hevy_public_api.logout()
		sys.exit()
	
	def update_button_pushed(self, button_id):
	
		self.apiCallable_button[button_id].setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
		self.apiCallable_button[button_id].setIconSize(QSize(24,24))
		self.apiCallable_button[button_id].setEnabled(False)
		self.apiCallable_stateLabel[button_id].setText("updating...")
		
		#self.launch_threadpool()
		worker = MyWorker(self.apiCallable[button_id],button_id)
		worker.emitter.done.connect(self.on_worker_done)
		self.pool.start(worker)

	def batch_button_pushed(self, name):
		print("start batch download",name)
		if name == "workouts":
			self.workoutsyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.workoutsyncbtn.setIconSize(QSize(24,24))
			self.workoutsyncbtn.setEnabled(False)
			self.workoutsyncbatchbtn.setEnabled(False)
			self.workoutsyncstateLabel.setText("updating...")
		elif name == "workout_events":
			self.workoutsyncbatchbtn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.workoutsyncbatchbtn.setIconSize(QSize(24,24))
			self.workoutsyncbatchbtn.setEnabled(False)
			self.workoutsyncbtn.setEnabled(False)
			self.workoutsyncbatchstateLabel.setText("updating...")
		elif name == "routines":
			self.routinesyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.routinesyncbtn.setIconSize(QSize(24,24))
			self.routinesyncbtn.setEnabled(False)
			self.routinesyncstateLabel.setText("updating...")
		elif name == "exercise_templates":
			self.exercisessyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.exercisessyncbtn.setIconSize(QSize(24,24))
			self.exercisessyncbtn.setEnabled(False)
			self.exercisessyncstateLabel.setText("updating...")
		elif name == "body_measurements":
			self.bodymeasuresyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.bodymeasuresyncbtn.setIconSize(QSize(24,24))
			self.bodymeasuresyncbtn.setEnabled(False)
			self.bodymeasuresyncstateLabel.setText("updating...")
		elif name == "body_measurements_1":
			self.bodymeasure1syncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.bodymeasure1syncbtn.setIconSize(QSize(24,24))
			self.bodymeasure1syncbtn.setEnabled(False)
			self.bodymeasure1syncstateLabel.setText("updating...")
		elif name == "strava_import_batch":
			self.stravaimportbtn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.stravaimportbtn.setIconSize(QSize(24,24))
			self.stravaimportbtn.setEnabled(False)
			#self.workoutsyncbtn.setEnabled(False)
			self.stravaimportstateLabel.setText("importing...")
		elif name == "check_version":
			self.check_version_btn.setIcon(self.loadIcon(self.script_folder+"/icons/spinner-solid.svg"))
			self.check_version_btn.setIconSize(QSize(24,24))
			self.check_version_btn.setEnabled(False)
			#self.workoutsyncbtn.setEnabled(False)
			self.check_version_output_label.setText("Running: " + __version__ + "\nGithub Release: "+"checking...")
		#self.launch_threadpool()
		worker = MyBatchWorker(name,0)
		worker.emitter.done.connect(self.on_batch_worker_done)
		self.pool.start(worker)
		#QThreadPool.globalInstance().start(worker)

	@Slot(str,int,int)
	def on_worker_done(self, worker, orig_id, status):
		# modify the UI
		print("task completed:", worker)
		
		self.apiCallable_button[orig_id].setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
		self.apiCallable_button[orig_id].setIconSize(QSize(24,24))
		self.apiCallable_button[orig_id].setEnabled(True)
		
		if status == 200:
			self.apiCallable_stateLabel[orig_id].setText("updated")
			
			if worker == "workout_count":
				if os.path.exists(self.user_folder+"/workout_count.json"):	
					with open(self.user_folder+"/workout_count.json", 'r') as file:
						workoutcount_data = json.load(file)
						self.remoteworkoutsLabel.setText("Remote Workouts: "+str(workoutcount_data["data"]["workout_count"]))
		elif status == 304:
			self.apiCallable_stateLabel[orig_id].setText("no update")
			
		
	
	@Slot(str,int,int)
	def on_batch_worker_done(self, worker, return_code, has_more):
		# modify the UI
		print("task completed:", worker, return_code, has_more)
		
		localWorkoutCount = len(os.listdir(self.user_folder+"/workouts"))-1
		self.localworkoutsLabel.setText("Local Workouts: "+str(localWorkoutCount))
		
		if has_more:
			if worker == "workouts":
				self.workoutsyncstateLabel.setText("updating... more")
			elif worker == "workout_events":
				self.workoutsyncbatchstateLabel.setText("updating... more")
			elif worker == "routines":
				self.routinesyncstateLabel.setText("updating... more")
			elif worker == "exercise_templates":
				self.exercisessyncstateLabel.setText("updating... more")
			elif worker == "body_measurements":
				self.bodymeasuresyncstateLabel.setText("updating... more")
				
		else:
			if worker == "workouts":
				self.workoutsyncstateLabel.setText("updating PRs")
				utb_prs.do_the_thing()
				self.workoutsyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.workoutsyncbtn.setIconSize(QSize(24,24))
				self.workoutsyncbtn.setEnabled(True)
				self.workoutsyncbatchbtn.setEnabled(True)
				self.workoutsyncstateLabel.setText("updated")
			elif worker == "workout_events":
				self.workoutsyncbatchstateLabel.setText("updating PRs")
				utb_prs.do_the_thing()
				self.workoutsyncbatchbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.workoutsyncbatchbtn.setIconSize(QSize(24,24))
				self.workoutsyncbtn.setEnabled(True)
				self.workoutsyncbatchbtn.setEnabled(True)
				self.workoutsyncbatchstateLabel.setText("updated")
			elif worker == "routines":
				self.routinesyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.routinesyncbtn.setIconSize(QSize(24,24))
				self.routinesyncbtn.setEnabled(True)
				self.routinesyncstateLabel.setText("updated")
			elif worker == "exercise_templates":
				self.exercisessyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.exercisessyncbtn.setIconSize(QSize(24,24))
				self.exercisessyncbtn.setEnabled(True)
				self.exercisessyncstateLabel.setText("updated")
			elif worker == "body_measurements":
				self.bodymeasuresyncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.bodymeasuresyncbtn.setIconSize(QSize(24,24))
				self.bodymeasuresyncbtn.setEnabled(True)
				self.bodymeasuresyncstateLabel.setText("updated")
			elif worker == "body_measurements_1":
				self.bodymeasure1syncbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.bodymeasure1syncbtn.setIconSize(QSize(24,24))
				self.bodymeasure1syncbtn.setEnabled(True)
				self.bodymeasure1syncstateLabel.setText("updated")
			elif worker == "strava_import_batch":
				self.stravaimportbtn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.stravaimportbtn.setIconSize(QSize(24,24))
				#self.workoutsyncbtn.setEnabled(True)
				self.stravaimportbtn.setEnabled(True)
				if return_code ==200:
					self.stravaimportstateLabel.setText("completed")
				elif return_code == 404:
					self.stravaimportstateLabel.setText("API details not found")
				else:
					self.stravaimportstateLabel.setText("failed for some reason")
			elif worker.startswith( "check_version"):
				self.check_version_btn.setIcon(self.loadIcon(self.script_folder+"/icons/cloud-arrow-down-solid.svg"))
				self.check_version_btn.setIconSize(QSize(24,24))
				#self.workoutsyncbtn.setEnabled(True)
				self.check_version_btn.setEnabled(True)
				if return_code ==200:
					self.check_version_output_label.setText("Running: " + __version__ + "\nGithub Release: "+worker[13:])
				elif return_code == 404:
					self.check_version_output_label.setText("API details not found\n")
				else:
					self.check_version_output_label.setText("failed for some reason\n")
		

		

	def loadIcon(self, path):
		img = QPixmap(path)
		qp = QPainter(img)
		qp.setCompositionMode(QPainter.CompositionMode_SourceIn)
		# You can enter any color you want here.
		qp.fillRect( img.rect(), QColor(self.palette().color(QPalette.Text)) ) 
		qp.end()
		ic = QIcon(img)
		return ic
		



class MyEmitter(QObject):
	# setting up custom signal
	done = Signal(str,int,int)

class MyWorker(QRunnable):

	def __init__(self, name, orig_id):
		super(MyWorker, self).__init__()
		self.name = name
		self.origId = orig_id
		self.emitter = MyEmitter()

	def run(self):
		#print(f"{self.name} api caller starting to run.")
		status = hevy_public_api.update_generic(self.name)
		#print(f"{self.name} api caller finishing up -> emit signal.")
		self.emitter.done.emit(str(self.name),self.origId,status)
		
		
class MyBatchWorker(QRunnable):

	def __init__(self, name, startIndex):
		super(MyBatchWorker, self).__init__()
		self.name = name
		self.startIndex = startIndex
		self.emitter = MyEmitter()
	
	@Slot()
	def run(self):
		#print(f"{self.name} api caller starting to run.")
		keepGoing = True
		page = 1
		while keepGoing:
			status = (200, False)
			try:
				if self.name == "workouts":
					status = hevy_public_api.batch_download("workouts", page)
					if status[1][0] < status[1][1]:
						page += 1
						status = (status[0], True)
					else:
						status = (status[0], False)
				elif self.name == "workout_events":
					status = hevy_public_api.batch_download("workout_events", page)
					if status[1][0] < status[1][1]:
						page += 1
						status = (status[0], True)
					else:
						status = (status[0], False)
				elif self.name == "routines":
					status = hevy_public_api.batch_download("routines", page)
					if status[1][0] < status[1][1]:
						page += 1
						status = (status[0], True)
					else:
						status = (status[0], False)
				elif self.name == "exercise_templates":
					status = hevy_public_api.batch_download("exercise_templates", page)
					if status[1][0] < status[1][1]:
						page += 1
						status = (status[0], True)
					else:
						status = (status[0], False)
				elif self.name == "body_measurements":
					status = hevy_public_api.batch_download("body_measurements", page)
					if status[1][0] < status[1][1]:
						page += 1
						status = (status[0], True)
					else:
						status = (status[0], False)
				elif self.name == "body_measurements_1":
					status = hevy_public_api.batch_download("body_measurements", page)
					if status[1][0] < status[1][1]:
						page += 1
						status = (status[0], False)
					else:
						status = (status[0], False)
				elif self.name == "strava_import_batch":
					#status = hevy_api.workouts_sync_batch()
					print("starting the thing")
					stravasuccess = strava_api.do_the_thing()
					print("finished the thing")
					status = (stravasuccess, False)
				elif self.name == "check_version":
					version = self.check_version()
					if str(version).startswith("v"): # We start our versions with "v", e.g. v25.1
						self.name += version
						status = (200, False)
					else:
						status = (version, False)
			except:
				print("exception")
				self.emitter.done.emit(str(self.name),0,False)
				break
			self.emitter.done.emit(str(self.name),status[0],status[1])
			keepGoing = status[1]
		#print(f"{self.name} api caller finishing up -> emit signal.")
		#self.emitter.done.emit(str(self.name),status[0],status[1])
		
	def check_version(self):
		url = "https://api.github.com/repos/SteveG/underthebar/releases/latest"
		
		# Optional: Include a User-Agent header as recommended by the GitHub API
		headers = {"User-Agent": "Python-Version-Checker"}
		
		try:
			response = requests.get(url, headers=headers)
			
			# Handle 404 if no releases exist or 403 if rate-limited
			if response.status_code == 200:
				release_data = response.json()
				
				# Extract the release tag name (e.g., "v1.1.0")
				latest_version = release_data["tag_name"]
				
				print(f"Current version: {__version__}")
				print(f"Latest version on GitHub: {latest_version}")
				
				return latest_version
			elif response.status_code == 404:
				print("No releases found for this repository.")
				return 404
			else:
				print(f"Failed to check updates. Status code: {response.status_code}")
				return response.status_code
				
				
		except requests.exceptions.RequestException as e:
			print(f"An error occurred while connecting to GitHub: {e}")
			return 404

if __name__ == "__main__":
	app = QApplication(sys.argv)
	
	app.setStyle("Fusion")

	# Now use a palette to switch to dark colors:
	palette = QPalette()
	palette.setColor(QPalette.Window, QColor(53, 53, 53))
	palette.setColor(QPalette.WindowText, Qt.white)
	palette.setColor(QPalette.Base, QColor(25, 25, 25))
	palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
	palette.setColor(QPalette.ToolTipBase, Qt.black)
	palette.setColor(QPalette.ToolTipText, Qt.white)
	palette.setColor(QPalette.Text, Qt.white)
	palette.setColor(QPalette.Button, QColor(53, 53, 53))
	palette.setColor(QPalette.ButtonText, Qt.white)
	palette.setColor(QPalette.BrightText, Qt.red)
	palette.setColor(QPalette.Link, QColor(42, 130, 218))
	palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
	palette.setColor(QPalette.HighlightedText, Qt.black)
	app.setPalette(palette)
	
	
	

	window = Setting("red")
	#window.setFixedSize(800,600)
	window.resize(1200,800)
	window.show()

	app.exec_()
