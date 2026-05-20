import numpy as np

def output(course,identifier='i_d',filename='output.csv',header=True,assessments=False,categories=False,weights=False,duedates=False,postdates=False,lettergrade=False,roundup=False,roundto50=None,subset=None,defer=None):
	"""output final grades and potentially other details

	Parameters
	----------
	course : class
	    A course class object with final grades calculated
	identifier : str
		A single str or array of strings with identifying information to be outputted (e.g. 'firstname', 'lastname', 'email', and/or 'i_d') (default: 'i_d')
	filename : str
		Name of file to ouput data to (default: 'output.csv')
	header : bool
		If True, a header is included in the output file that labels each column (default: False)
	assessments : bool
		If True, individual assessment grades will also be written to the output file (default: False)
	categories : bool
		If True, overall category grades will also be written to the output file (default: False)
	weights : bool
		If True, the weight of each assessement will also be written to the output file (default: False)
	duedates : bool
		If True, the due date of each assessment will also be written to the output file (default: False)
	postdates : bool
		If True, the grade posting date of each assessment will also be written to the output file (default: False)
	lettergrade : bool
		If True, the final grade written to the output file will be a letter grade (default: False)
	roundup : bool
		If True, final grades will be rounded up to the nearest integeger value
	roundto50 : None
		If set, all final grades between roundto50 and 50.0 will be rounded to 50.0 (default : None)
	subset : None
		If set, a boolean array that marks the subset of students whose data should be output (default: None)
	"""

	if subset is None:
		subset=np.ones(len(course.firstnames),bool)

	if defer is None:
		defer=np.zeros(len(course.firstnames),bool)

	final_grades=grade_maker(course.final_grades,lettergrade,roundup,roundto50)

	outfile=open(filename,'w')

	if isinstance(identifier,np.ndarray) or isinstance(identifier,list):
		nid=len(identifier)
	else:
		nid=1
		identifier=[identifier]

	if header:

		for identity in identifier:
			if 'firstname' in identity:
				outfile.write('First Name,')
			if 'lastname' in identity:
				outfile.write('Last Name,')
			if 'email' in identity:
				outfile.write('Email,')
			if 'i_d' in identity:
				outfile.write('ID,')

		if assessments:
			for i in range(0,len(course.assessments)):
				outfile.write('%s %s,' % (course.assessments[i].category,course.assessments[i].num))

				if weights:
					outfile.write('Weight,')

				if duedates:
					outfile.write('Due Date,')

				if postdates:
					outfile.write('Post Date,')

		if categories:
			for i in range(0,len(course.cat)):
				outfile.write('%s,' % (course.cat[i]))

				if weights:
					outfile.write('Weight,')

		outfile.write('Grade')

		outfile.write('\n')

	for i in range(0,len(course.firstnames)):

		if subset[i]:

			for identity in identifier:
				if 'firstname' in identity:
					outfile.write('%s,' % course.firstnames[i])
				if 'lastname' in identity:
					outfile.write('%s,' % course.lastnames[i])
				if 'email' in identity:
					outfile.write('%s,' % course.emails[i])
				if 'i_d' in identity:
					outfile.write('%s,' %course.i_ds[i])

			if assessments:
				for j in range(0,len(course.assessments)):
					outfile.write('%f,' % (course.grades[i][j]))

					if weights:
						outfile.write('%f,' % (course.weights[i][j]))

					if duedates:
						outfile.write('%s,' % (course.assessments[j].duedate))

					if postdates:
						outfile.write('%s,' % (course.assessments[j].postdate))

			if categories:
				for j in range(0,len(course.cat)):
					outfile.write('%f,' % (course.final_cat_grades[i][j]))

					if weights:
						outfile.write('%f,' % (course.catweights[i][j]))


			if defer[i]:
				outfile.write('DFR')
			elif lettergrade:
				outfile.write('%s' % final_grades[i])
			else:
				outfile.write('%f' % final_grades[i])
			outfile.write('\n')

	outfile.close()

def course_breakdown(course,filename='course_breakdown.csv',roundup=False,roundto50=None,subset=None):
	"""output all course details

	Parameters
	----------
	course : class
	    A course class object with final grades calculated
	filename : str
		Name of file to ouput data to (default: 'output.csv')
	roundup : bool
		If True, final grades will be rounded up to the nearest integeger value
	roundto50 : None
		If set, all final grades between roundto50 and 50.0 will be rounded to 50.0 (default : None)
	subset : None
		If set, a boolean array that marks the subset of students whose data should be output (default: None)
	"""

	if subset is None:
		subset=np.ones(len(course.firstnames),bool)

	final_grades=grade_maker(course.final_grades,lettergrade,roundup,roundto50)

	outfile=open(filename,'w')

	outfile.write('%s,%s,%s,%s/n' % (course.name,course.name,course.code,course.semester,course.year))
	outfile.write('\n')

	outfile.write('Assessment,Number,Due Date,Post Date')
	for i in range(0,len(assessments)):
		outfile.write('%s,%s,%s,%s\n' % (course.assessments[i].category,course.assessments[i].num,course.assessments[j].duedate[i],course.assessments[j].postdate[i]))

	outfile.write('\n')


	#Header

	outfile.write('ID,Surame,First name,Final Letter Grade,GPA,Total /100,')

	ncat=0

	for i in range(0,len(course.assessments)):

		if course.assessments[i].category != course.cat[ncat]:
			outfile.write('%s Grade Weight, Weighted %s Grade\n' % (course.cat[ncat],course.cat[ncat]))
			ncat+=1

		outfile.write('%s %s,' % (course.assessments[i].category,course.assessments[i].num))
		outfile.write('Grade /100, Weight /100','Weighted Grade')


	outfile.close()

def assessment_breakdown(course,firstname=None,lastname=None,i_d=None,email=None,arg=None):

	"""output grade breakdown for specific student

	Parameters
	----------
	course : class
	    A course class object with final grades calculated
	identifier : str
		A single str or array of strings with identifying information to be outputted (e.g. 'firstname', 'lastname', 'email', and/or 'i_d') (default: 'i_d')
	filename : str
		Name of file to ouput data to (default: 'output.csv')
	header : bool
		If True, a header is included in the output file that labels each column (default: False)
	assessments : bool
		If True, individual assessment grades will also be written to the output file (default: False)
	weights : bool
		If True, the weight of each assessement will also be written to the output file (default: False)
	duedates : bool
		If True, the due date of each assessment will also be written to the output file (default: False)
	postdates : bool
		If True, the grade posting date of each assessment will also be written to the output file (default: False)
	lettergrade : bool
		If True, the final grade written to the output file will be a letter grade (default: False)
	roundup : bool
		If True, final grades will be rounded up to the nearest integeger value
	roundto50 : None
		If set, all final grades between roundto50 and 50.0 will be rounded to 50.0 (default : None)
	subset : None
		If set, a boolean array that marks the subset of students whose data should be output (default: None)
	"""

	args=np.arange(0,len(course.firstnames),1)
	matches=np.ones(len(course.firstnames),dtype=bool)

	if firstname is not None:
		matches*=(course.firstnames==firstname)
	if lastname is not None:
		matches*=(course.lastnames==lastname)
	if i_d is not None:
		matches*=(course.i_ds==i_d)
	if email is not None:
		matches*=(course.emails==email)
	if arg is not None:
		matches*=(args==arg)

	if np.sum(matches)>1:
		print('ERROR: Please provide more identiying information')
		return -1
	elif np.sum(matches)==0:
		print('ERROR: Student Not Found')
		return -1            
	else:
		arg=int(args[matches][0])

	print(course.firstnames[arg],course.lastnames[arg],course.i_ds[arg])

	#Consider student:
	print('Grade in each assessment is: ')

	for i in range(0,len(course.assessments)):
		print(course.categories[i],course.nums[i],course.grades[arg][i])

def grade_breakdown(course,firstname=None,lastname=None,i_d=None,email=None,arg=None):

	"""output grade breakdown for specific student

	Parameters
	----------
	course : class
	    A course class object with final grades calculated
	identifier : str
		A single str or array of strings with identifying information to be outputted (e.g. 'firstname', 'lastname', 'email', and/or 'i_d') (default: 'i_d')
	filename : str
		Name of file to ouput data to (default: 'output.csv')
	header : bool
		If True, a header is included in the output file that labels each column (default: False)
	assessments : bool
		If True, individual assessment grades will also be written to the output file (default: False)
	weights : bool
		If True, the weight of each assessement will also be written to the output file (default: False)
	duedates : bool
		If True, the due date of each assessment will also be written to the output file (default: False)
	postdates : bool
		If True, the grade posting date of each assessment will also be written to the output file (default: False)
	lettergrade : bool
		If True, the final grade written to the output file will be a letter grade (default: False)
	roundup : bool
		If True, final grades will be rounded up to the nearest integeger value
	roundto50 : None
		If set, all final grades between roundto50 and 50.0 will be rounded to 50.0 (default : None)
	subset : None
		If set, a boolean array that marks the subset of students whose data should be output (default: None)
	"""

	args=np.arange(0,len(course.firstnames),1)
	matches=np.ones(len(course.firstnames),dtype=bool)

	if firstname is not None:
		matches*=(course.firstnames==firstname)
	if lastname is not None:
		matches*=(course.lastnames==lastname)
	if i_d is not None:
		matches*=(course.i_ds==i_d)
	if email is not None:
		matches*=(course.emails==email)
	if arg is not None:
		matches*=(args==arg)

	if np.sum(matches)>1:
		print('ERROR: Please provide more identiying information')
		return -1
	elif np.sum(matches)==0:
		print('ERROR: Student Not Found')
		return -1            
	else:
		arg=int(args[matches][0])

	print(course.firstnames[arg],course.lastnames[arg],course.i_ds[arg])

	#Consider student:
	print('Grade in each assessment is: ')

	for i in range(0,len(course.assessments)):
		print(course.categories[i],course.nums[i],course.grades[arg][i],course.weights[arg][i])

	print('')
	print('The default weighting scheme was: ',course.weights0[arg])
	print('The weightings used to calculate grade are: ',course.weights[arg])

	print('The default category weighting scheme was: ',course.catweights0[arg])
	print('The category weightings used to calculate grade are: ',course.catweights[arg])

	print('Grade fraction in each category are :',course.final_cat_fracs[arg])
	print('Grade in each category are :',course.final_cat_grades[arg])

	print('Final grade is :',course.final_grades[arg], letter_maker([course.final_grades[arg]]))


def petition(course,firstname=None,lastname=None,i_d=None,email=None,arg=None,separate=None):

	"""output grade breakdown for petition

	Parameters
	----------
	course : class
	    A course class object with final grades calculated
	identifier : str
		A single str or array of strings with identifying information to be outputted (e.g. 'firstname', 'lastname', 'email', and/or 'i_d') (default: 'i_d')
	filename : str
		Name of file to ouput data to (default: 'output.csv')
	header : bool
		If True, a header is included in the output file that labels each column (default: False)
	assessments : bool
		If True, individual assessment grades will also be written to the output file (default: False)
	weights : bool
		If True, the weight of each assessement will also be written to the output file (default: False)
	duedates : bool
		If True, the due date of each assessment will also be written to the output file (default: False)
	postdates : bool
		If True, the grade posting date of each assessment will also be written to the output file (default: False)
	lettergrade : bool
		If True, the final grade written to the output file will be a letter grade (default: False)
	roundup : bool
		If True, final grades will be rounded up to the nearest integeger value
	roundto50 : None
		If set, all final grades between roundto50 and 50.0 will be rounded to 50.0 (default : None)
	subset : None
		If set, a boolean array that marks the subset of students whose data should be output (default: None)
	"""

	args=np.arange(0,len(course.firstnames),1)
	matches=np.ones(len(course.firstnames),dtype=bool)

	if firstname is not None:
		matches*=(course.firstnames==firstname)
	if lastname is not None:
		matches*=(course.lastnames==lastname)
	if i_d is not None:
		matches*=(course.i_ds==i_d)
	if email is not None:
		matches*=(course.emails==email)
	if arg is not None:
		matches*=(args==arg)

	if np.sum(matches)>1:
		print('ERROR: Please provide more identiying information')
		return -1
	elif np.sum(matches)==0:
		print('ERROR: Student Not Found')
		return -1            
	else:
		arg=int(args[matches][0])
		print(course.firstnames[arg],course.lastnames[arg],course.i_ds[arg])



	cats=[]
	weights=[]
	weights0=[]
	grades=[]
	duedates=[]
	postdates=[]

	ncats=[]


	if separate is None:
		seps=['']
	else:
		seps=separate

	for i in range(0,len(course.assessments)):

		if course.categories[i] not in cats or course.categories[i] in seps:
			cats.append(course.categories[i])
			weights.append(0.0)
			weights0.append(0.0)
			grades.append(0.0)
			duedates.append('')
			postdates.append('')
			ncats.append(0)

			weights[-1]+=course.weights[arg][i]
			weights0[-1]+=course.weights0[arg][i]
			grades[-1]+=(course.grades[arg][i]*course.weights[arg][i])/100.0
			duedates[-1]=course.assessments[i].duedate
			postdates[-1]=course.assessments[i].postdate
			ncats[-1]=course.assessments[i].num

		elif course.categories[i] in cats:

			for j in range(0,len(cats)):
				if course.categories[i]==cats[j]:

					weights[j]+=course.weights[arg][i]
					weights0[j]=+course.weights0[arg][i]
					grades[j]+=(course.grades[arg][i]*course.weights[arg][i])/100.0

					#Use last date for when grade is posted
					if ncats[j]<course.assessments[i].num:
						duedates[j]=course.assessments[i].duedate
						postdates[j]=course.assessments[i].postdate
						ncats[j]=course.assessments[i].num

	print('Category,Weight,Grade,Due Date,Post Date')

	for i in range(0,len(cats)):

		if weights[i] != 0.:

			grades[i]*=(100.0/weights[i])

		print(cats[i],weights[i],grades[i],duedates[i],postdates[i])

	print('Final grade is :',course.final_grades[arg], letter_maker([course.final_grades[arg]]))


def grade_maker(grades,lettergrade=False,roundup=False,roundto50=None):
	"""convert an initial grade caluclation to a final form for output

	Parameters
	----------
	grades : class
	    initial caluclation of grades
	lettergrade : bool
		If True, the final grade written to the output file will be a letter grade (default: False)
	roundup : bool
		If True, final grades will be rounded up to the nearest integeger value
	roundto50 : None
		If set, all final grades between roundto50 and 50.0 will be rounded to 50.0 (default : None)
	"""


	new_grades=np.zeros(len(grades))

	if roundup:
		new_grades=np.ceil(grades)
	else:
		new_grades=grades

	if roundto50 is not None:
		indx=(new_grades>=roundto50) * (new_grades < 50.0)
		new_grades[indx]=50.0

	if lettergrade:
		new_grades=letter_maker(new_grades)

	return new_grades


def letter_maker(grades): 
	"""convert an numerical grade caluclation to a letter grade

	Parameters
	----------
	grades : class
	    initial caluclation of grades
	"""
	letter_grades=np.array([])

	lowers=[90,80,75,70,65,60,55,50,40,0]
	labels=['A+','A','B+','B','C+','C','D+','D','E','F']

	for grade in grades:

		for j in range(0,len(lowers)):
			if grade >= lowers[j]:
				letter_grades=np.append(letter_grades,labels[j])
				break
	return letter_grades





