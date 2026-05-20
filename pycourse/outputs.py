import numpy as np
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter
from datetime import date
from .penalties import penalty_calc,final_penalty_calc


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
	dfr : None
		If set, a boolean array that marks students with deferred standings(default: None)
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

	if 'xlsx' in filename:
		course_breakdown_excel(course,filename,roundup,roundto50,subset)
	else:
		course_breakdown_csv(course,filename,roundup,roundto50,subset)


def course_breakdown_csv(course,filename='course_breakdown.csv',roundup=False,roundto50=None,subset=None):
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

	lowers=np.flip([90,80,75,70,65,60,55,50,40,0])
	gpa_labels=np.flip(['9','8','7','6','5','4','3','2','1','0'])
	letter_labels=np.flip(['A+','A','B+','B','C+','C','D+','D','E','F'])

	grade_distribution=np.zeros(len(lowers))
	nstot=len(course.firstnames)

	for i in range(0,len(lowers)):
		if i<len(lowers)-1:
			gindx=(course.final_grades>=lowers[i])*(course.final_grades<lowers[i+1])
		else:
			gindx=(course.final_grades>=lowers[i])

		grade_distribution[i]=np.sum(gindx)

	if subset is None:
		subset=np.ones(len(course.firstnames),bool)

	final_grades=grade_maker(course.final_grades,False,roundup,roundto50)
	letter_grades=grade_maker(course.final_grades,True,roundup,roundto50)
	gpa_grades=grade_maker(course.final_grades,False,roundup,roundto50,True)

	outfile=open(filename,'w')

	outfile.write('%s,' % course.code)
	outfile.write('%s,' % course.semester)
	outfile.write('%s\n' % course.year)
	outfile.write('Date, %s\n' % date.today())

	outfile.write('\n')

	outfile.write('Assessment,Number,Due Date,Post Date, , ,')
	outfile.write('Grade,GPA,Letter, ,Distribution, ,Percent\n')

	ngrade=0

	for i in range(0,len(course.assessments)):
		outfile.write('%s,%s,%s,%s' % (course.assessments[i].category,course.assessments[i].num,course.assessments[i].duedate,course.assessments[i].postdate))

		if ngrade<len(lowers):
			outfile.write(', , ,')
			outfile.write('%f,%s,%s, ,' % (lowers[i],gpa_labels[i],letter_labels[i]))
			outfile.write('%f, ,%f\n' % (grade_distribution[i],100.0*grade_distribution[i]/nstot))
			ngrade+=1

		elif ngrade==len(lowers):
			outfile.write(', , ,')
			outfile.write(', , ,Total,')
			outfile.write('%i, ,%f\n' % (nstot,np.sum(grade_distribution)/nstot))
			ngrade+=1

		else:
			if len(lowers) > len(course.assessments):
				for j in range(len(course.assessments),len(lowers)):
					outfile.write(', , ,')
					outfile.write('%f,%s,%s, ,' % (lowers[j],gpa_labels[j],letter_labels[j]))
					outfile.write('%f, ,%f\n' % (grade_distribution[j],100.0*grade_distribution[j]/nstot))
					ngrade+=1

				outfile.write(', , ,')
				outfile.write(', , ,Total,')
				outfile.write('%i, ,%f\n' % (nstot,100.0*np.sum(grade_distribution)/nstot))
				ngrade+=1

			else:
				outfile.write('\n')


	outfile.write('\n')


	#Header

	outfile.write('ID,Surame,First name,Final Letter Grade,GPA,Total,')

	ncat=0

	for i in range(0,len(course.assessments)):

		if course.assessments[i].category != course.cat[ncat]:
			outfile.write('Total %s Grade, Total %s Grade Weight, Total Weighted %s Grade' % (course.cat[ncat],course.cat[ncat],course.cat[ncat]))
			ncat+=1
			if ncat<=len(course.cat):
				outfile.write(',')

		outfile.write('%s %s Grade,' % (course.assessments[i].category,course.assessments[i].num))
		outfile.write('%s %s Weight,' % (course.assessments[i].category,course.assessments[i].num))
		outfile.write('%s %s Weighted Grade,' % (course.assessments[i].category,course.assessments[i].num))


	outfile.write('Total %s Grade, Total %s Grade Weight, Total Weighted %s Grade,' % (course.cat[ncat],course.cat[ncat],course.cat[ncat]))


	outfile.write('Total\n')



	for i in range(0,len(course.firstnames)):

		#Find penalties
		penalties=penalty_calc(course,course.grades[i],course.penalties[i])

		if subset[i]:

			outfile.write('%s,' % course.i_ds[i])
			outfile.write('%s,' % course.lastnames[i])
			outfile.write('%s,' % course.firstnames[i])

			outfile.write('%s,' % letter_grades[i])
			outfile.write('%s,' % gpa_grades[i])
			outfile.write('%f,' % final_grades[i])

			ncat=0

			for j in range(0,len(course.assessments)):

				if course.assessments[j].category != course.cat[ncat]:
					outfile.write('%f,%f,%f,' % (course.final_cat_grades[i][ncat],course.catweights[i][ncat],course.final_cat_fracs[i][ncat]))
					ncat+=1

				outfile.write('%f,%f,%f,' % (course.grades[i][j]+penalties[j],course.weights[i][j],(course.grades[i][j]+penalties[j])*course.weights[i][j]/100.0))

			outfile.write('%f,%f,%f,' % (course.final_cat_grades[i][ncat],course.catweights[i][ncat],course.final_cat_fracs[i][ncat]))
			outfile.write('%f\n' % final_grades[i])


	outfile.close()

	print(f"Saved CSV file to {filename}")


def course_breakdown_excel(course, filename='course_breakdown.xlsx',
						   roundup=False, roundto50=None, subset=None):
	"""Output all course details to an Excel file with optional cell colouring."""

	#Get relevent information from course
	lowers = np.flip([90, 80, 75, 70, 65, 60, 55, 50, 40, 0])
	gpa_labels = np.flip(['9', '8', '7', '6', '5', '4', '3', '2', '1', '0'])
	letter_labels = np.flip(['A+', 'A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'E', 'F'])

	grade_distribution = np.zeros(len(lowers))
	nstot = len(course.firstnames)

	for i in range(len(lowers)):
		if i < len(lowers) - 1:
			gindx = (course.final_grades >= lowers[i]) * (course.final_grades < lowers[i + 1])
		else:
			gindx = (course.final_grades >= lowers[i])
		grade_distribution[i] = np.sum(gindx)

	if subset is None:
		subset = np.ones(len(course.firstnames), dtype=bool)

	final_grades = grade_maker(course.final_grades, False, roundup, roundto50)
	letter_grades = grade_maker(course.final_grades, True, roundup, roundto50)
	gpa_grades = grade_maker(course.final_grades, False, roundup, roundto50, True)

	# Create workbook
	wb = Workbook()
	ws = wb.active
	ws.title = "Course Breakdown"

	# Header fill style
	header_fill = PatternFill(fill_type="solid", start_color="D9EAF7", end_color="D9EAF7")
	bold_font = Font(bold=True)
	center_align = Alignment(horizontal="center", vertical="center")

	row = 1

	# Top course info
	ws.cell(row=row, column=1, value=course.code)
	ws.cell(row=row, column=2, value=course.semester)
	ws.cell(row=row, column=3, value=course.year)

	for col in range(1, 4):
		ws.cell(row=row, column=col).font = bold_font
		ws.cell(row=row, column=col).fill = header_fill

	row+=1

	ws.cell(row=row,column=1,value='Date')	

	cell=ws.cell(row=row,column=2,value=date.today())	
	cell.number_format='mm-dd-yyyy'

	for col in range(1,3):
		ws.cell(row=row, column=col).font = bold_font
		ws.cell(row=row, column=col).fill = header_fill

	row += 2

	# Assessment Headers
	headers1 = [
		'Assessment', 'Due Date', 'Post Date'
	]

	for col, value in enumerate(headers1, start=1):
		ws.cell(row=row, column=col, value=value)
		ws.cell(row=row, column=col).font = bold_font
		ws.cell(row=row, column=col).fill = header_fill
		ws.cell(row=row, column=col).alignment = center_align

	row += 1

	#Assessment data
	for i in range(len(course.assessments)):
		ws.cell(row=row, column=1, value='%s %s' % (course.assessments[i].category,course.assessments[i].num))
		ws.cell(row=row, column=2, value=course.assessments[i].duedate)
		ws.cell(row=row, column=3, value=course.assessments[i].postdate)
		row+=1

	row=4
	col=5

	ws.cell(row=row, column=col, value='Assessment')
	ws.cell(row=row, column=col).font = bold_font
	ws.cell(row=row, column=col).fill = header_fill
	ws.cell(row=row, column=col).alignment = center_align

	col+=1

	#Write scheme headers
	for i in range(0,len(course.schemes)):
		ws.cell(row=row, column=col, value='Scheme %i' % (i+1))
		ws.cell(row=row, column=col).font = bold_font
		ws.cell(row=row, column=col).fill = header_fill
		ws.cell(row=row, column=col).alignment = center_align
		col += 1


	row=5

	#Write scheme information
	for col,scheme in enumerate(course.schemes,start=5):
		if col==5:
			for i in range(0,len(scheme.categories)):
				cat=scheme.categories[i]
				ws.cell(row=row, column=col, value=cat)
				row+=1
			row=5

		for i in range(0,len(scheme.categories)):
			cat=scheme.categories[i]
			ws.cell(row=row, column=col+1, value=scheme.weights[cat])
			row+=1
		row=5


	#Enter grade breakdown information
	row=4
	headers2 = [
	   'Grade', 'GPA', 'Letter', '', 'Distribution', 'Percent'
	]

	colstart=5+len(course.schemes)+2

	for col, value in enumerate(headers2, start=colstart):
		ws.cell(row=row, column=col, value=value)
		if value !='':
			ws.cell(row=row, column=col).font = bold_font
			ws.cell(row=row, column=col).fill = header_fill
			ws.cell(row=row, column=col).alignment = center_align

	row+=1

	for i in range(0,len(lowers)):
		ws.cell(row=row, column=colstart, value=float(lowers[i]))
		ws.cell(row=row, column=colstart+1, value=gpa_labels[i])
		ws.cell(row=row, column=colstart+2, value=letter_labels[i])
		cell=ws.cell(row=row, column=colstart+4, value=float(grade_distribution[i]))
		cell.number_format = '0.00'
		cell=ws.cell(row=row, column=colstart+5, value=100.0 * grade_distribution[i] / nstot)
		cell.number_format = '0.00'

		row+=1

	ws.cell(row=row, column=colstart+3, value='Total')
	ws.cell(row=row, column=colstart+4, value=int(nstot))
	ws.cell(row=row, column=colstart+5, value=100.0*np.sum(grade_distribution) / nstot)


	row = max(len(course.assessments),len(lowers))+7

	# Student table header
	headers2 = ['ID', 'Surname', 'First name', 'Final Letter Grade', 'GPA', 'Total','Scheme']
	ncat = 0

	dynamic_headers = []

	for i in range(len(course.assessments)):
		if course.assessments[i].category != course.cat[ncat]:
			dynamic_headers.append(f'Total {course.cat[ncat]} Grade')
			dynamic_headers.append(f'Total {course.cat[ncat]} Grade Weight')
			dynamic_headers.append(f'Total Weighted {course.cat[ncat]} Grade')
			ncat += 1
		dynamic_headers.append(f'{course.assessments[i].category} {course.assessments[i].num} Grade')
		dynamic_headers.append(f'{course.assessments[i].category} {course.assessments[i].num} Weight')
		dynamic_headers.append(f'{course.assessments[i].category} {course.assessments[i].num} Weighted Grade')

	dynamic_headers.append(f'Total {course.cat[ncat]} Grade')
	dynamic_headers.append(f'Total {course.cat[ncat]} Grade Weight')
	dynamic_headers.append(f'Total Weighted {course.cat[ncat]} Grade')


	headers2.extend(dynamic_headers)
	headers2.append('Total')

	for col, value in enumerate(headers2, start=1):
		ws.cell(row=row, column=col, value=value)
		ws.cell(row=row, column=col).font = bold_font
		if 'Total' in value or (col>=4 and col<=7):
			ws.cell(row=row, column=col).fill = header_fill
		ws.cell(row=row, column=col).alignment = center_align


	row+=2

	# Student rows


	for i in range(len(course.firstnames)):

		#Find penalties
		penalties=penalty_calc(course,course.grades[i],course.penalties[i])

		if subset[i]:
			col = 1
			ws.cell(row=row, column=col, value=course.i_ds[i]); col += 1
			ws.cell(row=row, column=col, value=course.lastnames[i]); col += 1
			ws.cell(row=row, column=col, value=course.firstnames[i]); col += 1
			ws.cell(row=row, column=col, value=letter_grades[i]); col += 1
			ws.cell(row=row, column=col, value=gpa_grades[i]); col += 1
			ws.cell(row=row, column=col, value=float(final_grades[i])); total_col = col; col += 1
			ws.cell(row=row, column=col, value=course.nscheme[i]); col += 1

			ncat = 0
			for j in range(len(course.assessments)):
				if course.assessments[j].category != course.cat[ncat]:

					cell=ws.cell(row=row, column=col, value=float(course.final_cat_grades[i][ncat])); col += 1
					cell.number_format = '0.00'

					cell=ws.cell(row=row, column=col, value=float(course.catweights[i][ncat])); col += 1
					cell.number_format = '0.00'
	
					cell=ws.cell(row=row, column=col, value=float(course.final_cat_fracs[i][ncat])); col += 1
					cell.number_format = '0.00'

					ncat += 1

				cell=ws.cell(row=row, column=col, value=float(course.grades[i][j]+penalties[j])); col += 1
				cell.number_format = '0.00'

				cell=ws.cell(row=row, column=col, value=float(course.weights[i][j])); col += 1
				cell.number_format = '0.00'
				cell=ws.cell(row=row, column=col, value=float((course.grades[i][j]+penalties[j]) * course.weights[i][j] / 100.0)); col += 1
				cell.number_format = '0.00'

			#Write final category
			cell=ws.cell(row=row, column=col, value=float(course.final_cat_grades[i][ncat])); col += 1
			cell.number_format = '0.00'
			cell=ws.cell(row=row, column=col, value=float(course.catweights[i][ncat])); col += 1
			cell.number_format = '0.00'
			cell=ws.cell(row=row, column=col, value=float(course.final_cat_fracs[i][ncat])); col += 1
			cell.number_format = '0.00'
			cell=ws.cell(row=row, column=col, value=float(final_grades[i]))
			cell.number_format = '0.00'

			"""
			# Example colouring rule:
			# colour the whole row red if final grade < 50, green otherwise
			fill = fail_fill if final_grades[i] < 50 else pass_fill
			for c in range(1, col + 1):
				ws.cell(row=row, column=c).fill = fill
			"""
			row += 1

	# Optional: set some column widths
	"""
	widths = {
		1: 12, 2: 18, 3: 18, 4: 18, 5: 10, 6: 12
	}
	for col_idx, width in widths.items():
		ws.column_dimensions[chr(64 + col_idx)].width = width
	"""

	for col in ws.columns:
	    max_length = 0
	    col_letter = get_column_letter(col[0].column)

	    for cell in col:
	        if cell.value:
	            max_length = max(max_length, len(str(cell.value)))

	    ws.column_dimensions[col_letter].width = max_length + 2


	wb.save(filename)
	print(f"Saved Excel file to {filename}")

def assessment_breakdown(course,firstname=None,lastname=None,i_d=None,email=None,arg=None):

	"""output grade breakdown for specific student

	Parameters
	----------
	course : class
		A course class object with final grades calculated
	firstname : str
		Student's first name
	lastname : str
		Student's last name
	i_d : str
		Student's ID number
	email : str
		Student's email address
	arg : int
		Array location of student in course list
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

	#Find penalties
	penalties=penalty_calc(course,course.grades[arg],course.penalties[arg])

	print('Grade in each assessment is: ')

	for i in range(0,len(course.assessments)):
		print(course.categories[i],course.nums[i],course.grades[arg][i]+penalties[i])

def grade_breakdown(course,firstname=None,lastname=None,i_d=None,email=None,arg=None):

	"""output grade breakdown for specific student

	Parameters
	----------
	course : class
		A course class object with final grades calculated
	firstname : str
		Student's first name
	lastname : str
		Student's last name
	i_d : str
		Student's ID number
	email : str
		Student's email address
	arg : int
		Array location of student in course list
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

	#Find penalties
	penalties=penalty_calc(course,course.grades[arg],course.penalties[arg])

	for i in range(0,len(course.assessments)):
		print(course.categories[i],course.nums[i],course.grades[arg][i]+penalties[i],course.weights[arg][i])

	print('')
	print('Grades calculated using grading scheme %i' % course.nscheme[arg])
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
	firstname : str
		Student's first name
	lastname : str
		Student's last name
	i_d : str
		Student's ID number
	email : str
		Student's email address
	arg : int
		Array location of student in course list
	separate : str
		If given, separate assessments within category (default : None)
		Can be an array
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

	#Find penalties
	penalties=penalty_calc(course,course.grades[arg],course.penalties[arg])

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
			grades[-1]+=((course.grades[arg][i]+penalties[i])*course.weights[arg][i])/100.0
			duedates[-1]=course.assessments[i].duedate
			postdates[-1]=course.assessments[i].postdate
			ncats[-1]=course.assessments[i].num

		elif course.categories[i] in cats:

			for j in range(0,len(cats)):
				if course.categories[i]==cats[j]:

					weights[j]+=course.weights[arg][i]
					weights0[j]=+course.weights0[arg][i]
					grades[j]+=((course.grades[arg][i]+penalties[i])*course.weights[arg][i])/100.0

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


def grade_maker(grades,lettergrade=False,roundup=False,roundto50=None,gpagrade=False):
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
	gapgrade : bool
		If True, the final grade written to the output file will be a GPA grade (default: False)
		--> Trumps lettergrade
	"""


	new_grades=np.zeros(len(grades))

	if roundup:
		new_grades=np.ceil(grades)
	else:
		new_grades=grades

	if roundto50 is not None:
		indx=(new_grades>=roundto50) * (new_grades < 50.0)
		new_grades[indx]=50.0

	if gpagrade:
		new_grades=gpa_maker(new_grades)
	elif lettergrade:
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

def gpa_maker(grades): 
	"""convert an numerical grade caluclation to a letter grade

	Parameters
	----------
	grades : class
		initial caluclation of grades
	"""
	gpa_grades=np.array([])

	lowers=[90,80,75,70,65,60,55,50,40,0]
	labels=['9','8','7','6','5','4','3','2','1','0']

	for grade in grades:

		for j in range(0,len(lowers)):
			if grade >= lowers[j]:
				gpa_grades=np.append(gpa_grades,labels[j])
				break
	return gpa_grades





