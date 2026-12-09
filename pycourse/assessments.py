import numpy as np
import re
import matplotlib.pyplot as plt
import copy

class Assessment(object):

	def __init__(self,category,num,grades=None,scores=None,duedate=None,postdate=None,optional=False):
		"""Add an assessment to the course

		Parameters
		----------
		category : str
			Assessment category
		num : int
			Assessment number within the category
		grades : float
			Array of student grades
		scores : float
			Student scores on each submission 
			Must be shape nstudents x nquestions
		duedate : str
			Assessment due date (default: None)
		postdate : str
			Assessment grade posting data (default: None)
		optional : bool
			Is assessment optional or not? (default: False)
		"""

		self.category=category
		self.num=num

		
		if grades is not None:
			self.grades = np.vectorize(self._safe_float)(grades)
			self.final_grades = copy.copy(self.grades)
		else:
			self.grades=np.array([])
			self.final_grades=np.array([])

		self.ns=len(self.grades)
		self.durations=np.zeros(len(self.grades))

		
		if scores is not None:
			self.scores=scores
			self.ns,self.nq=scores.shape
			if len(self.grades)==0:
				self.grades=100.0*np.sum(self.scores,1)/self.nq
				self.final_grades = copy.copy(self.grades)
		else:
			self.scores=np.array([])
			self.nq=0
			
		self.nqs=np.ones(len(self.grades))*self.nq

		self.duedate=duedate
		self.postdate=postdate
		self.optional=optional

		#Student information
		self.firstnames=np.array([])
		self.lastnames=np.array([])
		self.i_ds=np.array([])
		self.emails=np.array([])

		#Questions Information
		self.questions=np.array([])
		self.options=np.array([])
		self.answers=np.array([])
		self.submissions=np.array([])
		self.graders=np.array([])
		self.answer_args=np.array([])
		self.no=0

		#Assessment and Question Analysis
		self.rates=np.array([])
		self.diffs=np.array([])
		self.stds=np.array([])
		self.qdiffs=np.array([])
		self.qstds=np.array([])
		self.tdiffs=np.array([])
		self.tdiffs=np.array([])

		self._analyze()

	def add_grades(self,grades=None,scores=None,graders=None):
		"""Add submissions to specific questions

		Parameters
		----------
		grades : float
			Array of student grades      
		scores : float
			Student scores on each submission 
			Must be shape nstudents x nquestions
		graders : array
			Identifiers that mark who graded each submission 
			Must be either length nstudents, length nquestions or shape nstudents x nquestions
		"""

		if grades is not None: 
			self.grades=np.append(self.grades,np.vectorize(self._safe_float)(grades))
			self.final_grades = copy.copy(self.grades)
			self.ns=len(self.grades)
			
		if scores is not None:
			nstudents,nquestions=scores.shape
			if self.ns==0: 
				self.ns=nstudents
			elif grades is None and self.ns!=nstudents:
				self.ns+=nstudents
				
			self.nq=nquestions
			
			if len(self.scores)>0: 
				self.scores=self.scores.flatten()
				
			for i in range(0,nstudents):
				self.scores=np.append(self.scores,np.vectorize(self._safe_float)(scores[i]))


			self.scores=np.reshape(self.scores,(self.ns,self.nq))

			
			if len(self.grades)!=len(self.scores) :
				self.grades=100.0*np.sum(self.scores,1)/self.nq
				self.final_grades = copy.copy(self.grades)

			self.nqs=np.ones(len(self.grades))*self.nq

			try:
				np.testing.assert_allclose(100.0*np.sum(self.scores,1)/nquestions,self.grades,rtol=0.01)   
			except:
				raise ValueError(
					f"add_grade error: Summing individual scores does not match final grades provided")
				
		if graders is not None:

			if self.nq==0:
				nq=1
			else:
				nq=self.nq

			if graders.ndim==1:
				if len(graders)==self.ns:
					self.graders=np.repeat(graders,nq).reshape(self.ns,nq)
				elif len(graders)==nq:
					self.graders=np.tile(graders,self.ns).reshape(self.ns,nq)
			else:
				self.graders=graders


		self._analyze()

	
	def add_student(self,firstname,lastname,i_d,email):

		"""Add a student to the assessment

		Parameters
		----------
		firstname : str
			Student's first name
		lastname : str
			Student's last name
		i_d : int
			Student's ID number
		email : str
			Student's email address
		"""

		self.firstnames=np.append(self.firstnames,firstname)
		self.lastnames=np.append(self.lastnames,lastname)
		self.i_ds=np.append(self.i_ds,i_d)
		self.emails=np.append( self.emails,email)

	def add_students(self,firstnames,lastnames,i_ds,emails):
		"""Add an array of students to the assessment

		Parameters
		----------
		firstnames : str
			Student first names
		lastnames : str
			Student last names
		i_ds : int
			Student ID numbers
		emails : str
			Student email addresses
		"""
		for i in range(len(firstnames)):
			self.add_student(firstnames[i],lastnames[i],i_ds[i],emails[i])

		#Sanity check:
		self.ns=len(self.firstnames)

		if self.ns!=len(self.grades):
			raise ValueError(f'Number of students "{self.ns}" does not match number of grades provided "{len(self.grades)}".')

	def add_questions(self,questions=None,options=None,answers=None,submissions=None):
		"""Add submissions to specific questions

		Parameters
		----------
		questions : str
			Assessment questions
			Must be length nquestions or shape nstudents x nquestions
		options : str
			Solution options for each questions (i.e. [A,B,C,D] for multiple choice question) 
			Must be length noptions, shape nquestions x noptions or shape nstudents x nquestions x noptions
		answers : str
			Answer to each question
			Must be length nquestions or shape nstudents x nquestions
		submissions : str
			Student submissions 
			Must be shape nstudents x nquestions  

		"""
		
		if questions is not None:

			if questions.ndim==1:
				self.questions = np.tile(questions, (self.ns, 1))
			else:
				self.questions=questions

			self.nq=len(self.questions[0])
			self.nqs=np.ones(len(self.grades))*self.nq

		if options is not None:
			if options.ndim == 1:
				if self.nq == 0:
					raise ValueError("add_questions: options need questions or scores first, so the number of questions is known")
				self.no = len(options)
				self.options = np.tile(options, (self.ns, self.nq, 1))
			else:
				self.options=options
				self.no=options.shape[-1]

		if answers is not None: 
			if answers.ndim==1:
				self.answers=np.tile(answers, (self.ns, 1))
			else:
				self.answers=answers

		
		if submissions is not None: 
			self.submissions=submissions
			nstudents,nquestions=submissions.shape

			if answers is not None:
				if len(self.scores)==0: self.scores=(submissions==answers).astype(float)
				if len(self.grades)==0: self.grades=np.sum(scores,1)
			
		if len(self.scores)>0:
			nstudents,nquestions=self.scores.shape

			try:
				np.testing.assert_allclose(100.0*np.sum(self.scores,1)/nquestions,self.grades,rtol=0.01)   
			except:
				raise ValueError(
					f"add_grade error: Summing individual scores does not match final grades provided")

		self._analyze()        
		self._qanalyze()

	def banksync(self,bank):
		uqmatch=self._uqmatch()
		
		bmatch=self._bmatch(bank)
	   
		if len(bank.f_indices)>0: 
			self.f_indices=bank.f_indices[bmatch]
			self.qf_indices=self.f_indices[uqmatch]

		if len(bank.f_stds)>0: 
			self.f_stds=bank.f_stds[bmatch]
			self.qf_stds=self.f_stds[uqmatch]

		if len(bank.d_indices)>0: 
			self.d_indices=bank.d_indices[bmatch]
			self.qd_indices=self.d_indices[uqmatch]

		if len(bank.d_effs)>0: 
			self.d_effs=bank.d_effs[bmatch]
			self.qd_effs=self.d_effs[uqmatch]
			
	def adjust_grade(self,firstname=None,lastname=None,i_d=None,email=None,arg=None,grade=None,qarg=None,treatment='bonus'):
		"""Adjust student final grades

		Parameters
		----------
		firstname : str
			Student first name
		lastname : str
			Student last name
		i_d : int
			Student ID number
		email : str
			Student email address
		arg : int
			Argument for student's location in course array
		grade : float
			Directly provided the student adjusted final grade
		qarg : int
			Array argument for question that require adjustment
		treatment : str
			Method of adjustment, with no grades over 100 allowed
				-- if bonus, the question is treated as a bonus question
				-- if drop, question is dropped completely whether answered correctly or not
		"""

		#Unless arg is specifically given, search for student in course
		if arg is None:
			arg=self._student_search(firstname,lastname,i_d,email)

		#Set assessment grade if provided
		if grade is not None:
			self.final_grades[arg]=grade
			
		#Search for individual question if argument provided
		elif qarg is not None:
			if treatment=='bonus':
					self.nqs[arg]-=1
					self.final_grades[arg]=100.0*(self.grades[arg]*self.nq/100.0)/self.nqs[arg]
			elif treatment=='drop':
				new_scores=copy.copy(self.scores[arg])
				if new_scores[qarg]==0.:
					self.nqs[arg]-=1

				if self.nqs[arg]!=self.nq:
					new_score_sum=np.sum(new_scores)
					self.final_grades[arg]=100.0*new_score_sum/self.nqs[arg]

			if self.final_grades[arg] > 100:
				self.final_grades[arg]=100.0

		self._analyze()

	def adjust_grades(self,firstnames=None,lastnames=None,i_ds=None,emails=None,args=None, grades=None,treatment='bonus'):
		"""Adjust student final grades for select students

		Parameters
		----------
		firstname : str
			Student first name
		lastname : str
			Student last name
		i_d : int
			Student ID number
		email : str
			Student email address
		arg : int
			Argument for student's location in course array
		grade : float
			Directly provided the students adjusted final grade
		treatment : str
			Method of adjustment, with no grades over 100 allowed
				-- if bonus, the question is treated as a bonus question
				-- if drop, question is dropped completely whether answered correctly or not
		"""

		for i in range(0,len(grades)):
			if args is None:
				firstname = firstnames[i] if firstnames is not None else None
				lastname = lastnames[i] if lastnames is not None else None
				i_d = i_ds[i] if i_ds is not None else None
				email = emails[i] if emails is not None else None

				arg=self._student_search(firstname,lastname,i_d,email)
				
			else:
				arg=args[i]

			self.adjust_grade(arg=arg,grade=grades[i],treatment=treatment)

	def adjust_question_grade(self,question=None,qarg=None,treatment='bonus'):
		"""Adjust student final grades for students with select questions

		Parameters
		----------
		qargs : int
			Array argument for questions that require adjustment
		treatment : str
			Method of adjustment, with no grades over 100 allowed
				-- if bonus, the question is treated as a bonus question
				-- if drop, question is dropped completely whether answered correctly or not
		"""           
		if question is not None:
			for i in range(0,len(self.questions)):
				qindx=np.isin(self.questions[i],question)
				qsum=np.sum(qindx)
				if qsum>0:
					qarg=np.argwhere(self.questions[i]==question).flatten()[0]
					self.adjust_grade(arg=i,qarg=qarg,treatment=treatment)
	
		elif qarg is not None:
			for i in range(0,len(self.grades)):
				self.adjust_grade(arg=i,qarg=qarg,treatment=treatment)

	def reset(self):
		"""Reset adjusted grades to original grades
		"""

		self.nqs=np.ones(len(self.grades))*self.nq
		self.final_grades=copy.copy(self.grades)
		self._analyze()

	def response_distributions(self,nq=None,nlabel=20,vertical=True):
		"""Determine and plot student response distributions for select questions

		Parameters
		----------
		nq : int
			Questions for which distribution will be determined
		nlabel : int
			Number of characters to show for option labels
		vertical : bool
			Vertical x-labels (default:True)
		"""

		if nq is None:
			nplots=np.arange(len(self.unique_questions))
		elif isinstance(nq,int) or isinstance(nq,float):
			nplots=[nq]
		else:
			nplots=nq

		for i in nplots:

			xlabels=np.array([])
			for j in range(0,len(self.unique_options[i])):
				xlabels=np.append(xlabels,self.unique_options[i][j][:nlabel])
			
			plt.title('Question %i: %s' % (i,self.unique_questions[i][:nlabel]))
			plt.scatter(xlabels,self.rates[i])
			plt.scatter(xlabels[self.answer_args[i]],self.rates[i][self.answer_args[i]],c='r')
			if vertical: plt.xticks(rotation='vertical')
			plt.xlabel('Possible Answers')
			plt.ylabel('Selection Rate')

			plt.show()
			plt.close()

	def question_difficulties(self,plot=True):
		"""Plot distribution of question difficulties
		"""

		if len(self.qdiffs)>0:
			plt.hist(self.qdiffs)
			plt.xlabel('Question Difficulty')

			plt.show()
			plt.close()

			plt.scatter(self.qdiffs,self.qstds)
			plt.xlabel('Question Difficulty')
			plt.ylabel('Response Standard Deviation')
			plt.show()
			plt.close()

		elif len(self.diffs)>0:
			
			plt.hist(self.diffs)
			plt.xlabel('Question Difficulty')

			plt.show()
			plt.close()

			plt.scatter(self.diffs,self.stds)
			plt.xlabel('Question Difficulty')
			plt.ylabel('Response Standard Deviation')
			plt.show()
			plt.close()

	
	def test_difficulties(self,plot=True):
		"""Plot distribution of test difficulties
		"""

		if len(self.tdiffs)>0:
			plt.hist(self.tdiffs)
			plt.xlabel('Test Difficulty')

			plt.show()
			plt.close()

			plt.scatter(self.tdiffs,self.tstds)
			plt.xlabel('Test Difficulty')
			plt.ylabel('Question Difficulty Standard Deviation')

			plt.show()
			plt.close()


	def _analyze(self):
		"""Run analysis on assessment, calculating key parameters like mean, standard deviation, etc.
		- Note that diffs and stds are calculating assuming questions are the same for all students
		"""

		self.mean=np.mean(self.final_grades)
		self.std=np.std(self.final_grades)

		if len(self.scores)>0:
			self.ns,self.nq=self.scores.shape
			self.diffs=np.mean(self.scores,axis=0)*100.0
			self.stds=np.std(self.scores,axis=0)*100.0

	def _qanalyze(self):
		"""Run analysis on assessment questions, calculating key parameters like mean difficulty, standard deviation, etc.
		- Note analysis is calculated for unqiue questions, not necesssarily corresponding to test order
		"""
	
		self.unique_questions=np.unique(self.questions)

		self.unique_options=np.array([])
		self.qdiffs=np.zeros(len(self.unique_questions))
		self.qstds=np.zeros(len(self.unique_questions))
		
		for i,uq in enumerate(self.unique_questions):
			qmatch=(self.questions==uq)
			
			self.qdiffs[i]=100.0*np.sum(self.scores[qmatch])/np.sum(qmatch)
			self.qstds[i]=100.0*np.std(self.scores[qmatch])
		
		if len(self.answers)>0 and len(self.options)>0:
			ns,nq,no=self.options.shape
			
			self.rates=np.zeros([len(self.unique_questions),no])
			
			unique_answers=np.array([])
			unique_options=np.array([])
			answer_args=np.array([])
			
			for i,uq in enumerate(self.unique_questions):
				qmatch=(self.questions==uq)    
				unique_answers=self.answers[qmatch][0]
				unique_options=self.options[qmatch][0]
				
				answer_args=np.append(answer_args,np.isin(unique_options,unique_answers))
				self.unique_options=np.append(self.unique_options,unique_options)
					
				for j,uo in enumerate(unique_options):
					umatch=(self.submissions[qmatch]==uo)
					self.rates[i][j]=100.0*np.sum(umatch)/len(umatch)
					
			self.answer_args=answer_args.reshape(len(self.unique_questions),no).astype(bool)
			self.unique_options=self.unique_options.reshape(len(self.unique_questions),no)

		#Calculate test difficulties
		uqmatch=self._uqmatch()
		self.tdiffs=np.mean(self.qdiffs[uqmatch],axis=1)
		self.tstds=np.std(self.qdiffs[uqmatch],axis=1)

	def _safe_float(self,x):
		"""Helper function for succesfully converting input string grades to float
		"""
		try:
			return float(x)
		except (ValueError, TypeError):
			return 0.0

	def _remove_percentage(self,x):
		"""Helper function for removing % sign from grade inputs
		"""
		match = re.search(r'-?\d+\.?\d*', x)
		return float(match.group()) if match else 0.0

	def _clean(self,s):
		return re.sub(r'[^\w\s]', '', s.lower().strip())

	def _uqmatch(self):
		
		uqmatch=[]
	
		for student_questions in self.questions:
		
			for sq in student_questions:
	
				sq_clean = self._clean(sq)
				best = next((s for s in self.unique_questions if self._clean(s) in sq_clean), None)
	
				idx = list(self.unique_questions).index(best)
				uqmatch.append(idx)

		uqmatch=np.array(uqmatch).reshape(self.ns,self.nq)
		
		return uqmatch

	def _bmatch(self,bank):
		
		bmatch=[]
			
		for uq in self.unique_questions:
			
			uq_clean = self._clean(uq)
			
			best = next((bq for bq in bank.questions if self._clean(bq) in uq_clean), None)
			
			idx = list(bank.questions).index(best)
	
			bmatch.append(idx)
		
		return bmatch

	
	def _student_search(self,firstname=None,lastname=None,i_d=None,email=None):

		args=np.arange(len(self.firstnames))
		matches=np.ones(len(self.firstnames),dtype=bool)

		if firstname is not None:
			matches*=(self.firstnames==firstname)
		if lastname is not None:
			matches*=(self.lastnames==lastname)
		if i_d is not None:
			matches*=(self.i_ds==i_d)
		if email is not None:
			matches*=(self.emails==email)

		if np.sum(matches)>1:
			raise ValueError(
				f"Multiple students found with firstname: {firstname}, lastname: {lastname}, i_d: {i_d}, or email: {email}."
				f"Provide more information"
				)
		elif np.sum(matches)==0:
			raise ValueError(
				f"No student found with firstname: {firstname}, lastname: {lastname}, i_d: {i_d}, or email: {email}."
				f"Provide more information"
				)
		else:
			return int(args[matches][0])
