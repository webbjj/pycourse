import numpy as np
import pickle

def save(course,filename='course.pkl'):
	"""save course to a pickle file

	Parameters
	----------
	course : class
	    A course class object with final grades calculated
	filename : str
		Name of file to save course to (default: 'course.pkl')
	"""


	with open(filename, 'wb') as file:
		pickle.dump(course, file)

	return

def load(filename='course.pkl'):
	"""save course to a pickle file

	Parameters
	----------
	filename : str
		Name of file to loud course to (default: 'course.pkl')
	"""


	with open(filename, 'rb') as file:
		course = pickle.load(file)

	return course






