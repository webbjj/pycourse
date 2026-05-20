import numpy as np
import matplotlib.pyplot as plt



def analyze(course,category=None,assessment=None,num=None):

	if category is None and assessment is None:
		grade_distribution(course.final_grades,grade_name='Final Grade')
	elif category is not None:
		for i in range(0,len(course.cat)):
			if category==course.cat[i]:
				grade_distribution(course.final_cat_grades[:,i],grade_name='%s Grade' % course.cat[i])

def grade_distribution(grades,grade_name='Grade'):

	plt.hist(grades)
	plt.xlabel(grade_name)
	plt.ylabel('N')
	plt.show()
	plt.close()

	print('MEAN: ',np.mean(grades))
	print('MEDIAN: ',np.median(grades))
	print('STD: ',np.std(grades))

	print('')

	###Check grade distribution
	print('N < 50% :',np.sum(grades<50.0),np.sum(grades<50.0)/len(grades))
	print('N > 80% :',np.sum(grades>80.0),np.sum(grades>80.0)/len(grades))
