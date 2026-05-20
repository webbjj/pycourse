import pycourse as pyc
import numpy as np


nstudents=10
expected_grades=np.arange(10,110,10)

firstnames=np.random.rand(nstudents)
lastnames=np.random.rand(nstudents)
emails=np.random.rand(nstudents)
i_ds=np.random.rand(nstudents)


def course_check(course,nc,na,weights0,penalty=0,tol=0.001,factor=None):

		#Check keeper array
		print('GRADES',course.grades)
		print('KEEPERS ',nc,na,nstudents,penalty,course.keepers)
		assert abs(np.sum(course.keepers)-nc*na*nstudents) <= tol
		
		#Check weights0 array
		assert len(course.weights0[0]) == int(nc*na)
		assert np.sum(np.fabs(course.weights0-weights0)) <=tol
		
		#Check final grades are as expected
		print('FINAL GRADES:',course.final_grades)
		print('EXPECTED:',expected_grades)


		if penalty==0:
			if factor is None: factor=course.grades[:,0]*course.weights[:,0]*-1/100.0
			print('FACTOR:',factor)
			assert np.sum(np.fabs(course.final_grades - expected_grades-factor)) <= tol
		else:
			if factor is None: factor=penalty*course.weights[0][0]/100.0
			print('FACTOR:',factor)
			assert np.sum(np.fabs(course.final_grades - expected_grades-factor)) <= tol


def test_penalties_by_reduction(tol=0.001):
	ncats=[1,2,3,4]
	nassess=[2,3,4,5]
	reduction=-10

	for nc in ncats:
		for na in nassess:
			npens=[1]

			for npen in npens:

				cat_names=np.linspace(1,nc,nc).astype(str)
				cat_weights=np.random.rand(nc)
				cat_weights*=(100.0/np.sum(cat_weights))

				scheme=pyc.GradingScheme(cat_names,weights=cat_weights)

				course=pyc.Course('TEST')
				course.add_students(firstnames,lastnames,emails,i_ds)

				print(nc,na,npen,cat_names)

				for i in range(0,nc):
					for j in range(1,na+1):
						course.add_assessment(cat_names[i],j,expected_grades)

				for i in range(0,len(firstnames)):
					for j in range(0,npen):
						course.add_penalty(firstname=firstnames[i],lastname=lastnames[i],category=cat_names[npen-1],num=1,reduction=reduction)

					print(course.penalties[i].categories)
					print(course.penalties[i].nums)
					print(course.penalties[i].reductions)
					print(course.penalties[i].grades)

				course.calc_grades(scheme)

				for i in range(0,nstudents):
					print('STUDENTS: ',nc,na,npen,course.categories,course.weights[i],course.final_cat_grades[i],course.grades[i],course.final_grades[i],expected_grades[i],course.keepers[i])

				#Check weights0 array
				weights0=np.array([])
				for i in range(0,len(cat_weights)):
					weights0=np.append(weights0,np.ones(na)*(cat_weights[i]/na))

				course_check(course,nc,na,weights0,penalty=reduction,tol=tol)

def test_penalties_by_grade(tol=0.001):
	ncats=[1,2,3,4]
	nassess=[2,3,4,5]
	reduction=0

	for nc in ncats:
		for na in nassess:
			npens=[1]

			for npen in npens:

				cat_names=np.linspace(1,nc,nc).astype(str)
				cat_weights=np.random.rand(nc)
				cat_weights*=(100.0/np.sum(cat_weights))

				scheme=pyc.GradingScheme(cat_names,weights=cat_weights)

				course=pyc.Course('TEST')
				course.add_students(firstnames,lastnames,emails,i_ds)

				print(nc,na,npen,cat_names)

				for i in range(0,nc):
					for j in range(1,na+1):
						course.add_assessment(cat_names[i],j,expected_grades)

				for i in range(0,len(firstnames)):
					for j in range(0,npen):
						course.add_penalty(firstname=firstnames[i],lastname=lastnames[i],category=cat_names[npen-1],num=1,grade=reduction)

					print(course.penalties[i].categories)
					print(course.penalties[i].nums)
					print(course.penalties[i].reductions)
					print(course.penalties[i].grades)

				course.calc_grades(scheme)

				for i in range(0,nstudents):
					print('STUDENTS: ',nc,na,npen,course.categories,course.weights[i],course.final_cat_grades[i],course.grades[i],course.final_grades[i],expected_grades[i],course.keepers[i])

				#Check weights0 array
				weights0=np.array([])
				for i in range(0,len(cat_weights)):
					weights0=np.append(weights0,np.ones(na)*(cat_weights[i]/na))

				course_check(course,nc,na,weights0,penalty=reduction,tol=tol)

				break
			break
		break

