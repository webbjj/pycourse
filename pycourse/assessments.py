import numpy as np
from .questions import Question
import re
import matplotlib.pyplot as plt
import copy

class Assessment(object):

    def __init__(self,category,num,grades,duedate=None,postdate=None,optional=False):
        """Add an assessment to the course

        Parameters
        ----------
        category : str
            Assessment category
        num : int
            Assessment number within the category
        grades : float
            Array of student grades
        duedate : str
            Assessment due date (default: None)
        postdate : str
            Assessment grade posting data (default: None)
        optional : bool
            Is assessment optional or not? (default: False)
        """

        self.category=category
        self.num=num
        self.grades = np.vectorize(self._safe_float)(grades)
        self.final_grades = copy.copy(self.grades)

        self.duedate=duedate
        self.postdate=postdate
        self.optional=optional

        #Student information
        self.firstnames=np.array([])
        self.lastnames=np.array([])
        self.i_ds=np.array([])
        self.emails=np.array([])

        self.submissions=np.array([])
        self.scores=np.array([])
        self.graders=np.array([])
        self.options=np.array([])
        self.answers=np.array([])
        self.answer_args=np.array([])
        self.nq=0
        self.ns=0

        self.rates=np.array([])
        self.qdiffs=np.array([])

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

        self.ns=len(self.firstnames)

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


    def add_submissions(self,submissions=None,scores=None,graders=None):
        """Add submissions to specific questions

        Parameters
        ----------
        submissions : str
            Student submissions
        scores : float
            Student scores on each submission
        graders : array
            Identifiers that mark who graded each submission
        """

        if graders is not None:
            self.graders=graders

        if submissions is not None: 
            self.submissions=submissions

        if scores is not None:
            nstudents,nquestions=scores.shape
            for i in range(0,nstudents):
                self.scores=np.append(self.scores,np.vectorize(self._safe_float)(scores[i]))

            self.scores=np.reshape(self.scores,(nstudents,nquestions))

        self._analyze()

    def add_questions(self,answers=None,options=None):
        """Add individual assessment questions

        Parameters
        ----------
        answers : str
            Answer to each question
        options : str
            Solution options for each questions (i.e. [A,B,C,D] for multiple choice question)
        """

        if options.ndim == 1:
            no=len(options)
            options=np.tile(options,len(answers))
            options=np.reshape(options,(len(answers),no))

        nq,no=options.shape

        for i in range(0,nq):
            if options is not None: self.options=np.append(self.options,options[i])
            if answers is not None: self.answers=np.append(self.answers,answers[i])

            if answers is not None and options is not None:
                self.answer_args=np.append(self.answer_args,np.isin(options[i], answers[i]))

        if options is not None: 
            self.options=np.reshape(self.options,(nq,no))
            if answers is not None:
                self.answer_args=np.reshape(self.answer_args,(nq,no)).astype(bool)

        self._analyze()

    def adjust_grade(self,firstname=None,lastname=None,i_d=None,email=None,arg=None,grade=None,qargs=None,treatment='bonus'):
        """Adjust student final grades

        Parameters
        ----------
        grade : float
            Directly provided the students adjusted final grade
        firstnames : str
            Student first names
        lastnames : str
            Student last names
        i_ds : int
            Student ID numbers
        emails : str
            Student email addresses
        arg : int
            Argument for student's location in course array
        grade : float
            Directly provided the students adjusted final grade
        qargs : int
            Array argument for questions that require adjustment
        treatment : str
            Method of adjustment, with no grades over 100 allowed
                -- if bonus, the question is treated as a bonus question
                -- if drop, question is dropped completely whether answered correctly or not
        """

        #Unless arg is specifically given, search for student in course
        if arg is None:
            arg=self._student_search(firstname,lastname,i_d,email)

        if grade is not None:
            self.final_grades[arg]=grade
        elif qargs is not None:
            if treatment=='bonus':
                    self.final_grades[arg]=100.0*(self.grades[arg]*self.nq/100.0)/(self.nq-len(qargs))
            elif treatment=='drop':
                new_scores=copy.copy(self.scores[arg])
                nq=self.nq
                for j in range(0,len(qargs)):
                    if new_scores[int(qargs[j])]==0.:
                        nq-=1

                if nq!=self.nq:
                    new_score_sum=np.sum(new_scores)
                    self.final_grades[arg]=100.0*new_score_sum/nq

            if self.final_grades[arg] > 100:
                self.final_grades[arg]=100.0

        self._analyze()

    def adjust_grades(self,grades, args=None):
        """Adjust student final grades for select questions

        Parameters
        ----------
        grade : float
            Directly provided the students adjusted final grade
        args : int
            Arguments for student's location in course array (default:None means all grades adjusted)
        """

        if args is None:
            for i in range(0,len(self.grades)):
                self.adjust_grade(arg=i,grade=grades[i])
        else:
            for arg,i in enumerate(args):
                self.adjust_grade(arg=arg,grade=grades[i])

    def adjust_question_grades(self,qargs,treatment='bonus'):
        """Adjust student final grades for select questions

        Parameters
        ----------
        qargs : int
            Array argument for questions that require adjustment
        treatment : str
            Method of adjustment, with no grades over 100 allowed
                -- if bonus, the question is treated as a bonus question
                -- if drop, question is dropped completely whether answered correctly or not
        """

        for i in range(0,len(self.grades)):
            self.adjust_grade(arg=i,qargs=qargs,treatment=treatment)

    def reset(self):
        """Reset adjust grades to original grades
        """


        self.final_grades=copy.copy(self.grades)
        self._analyze()

    def question_distributions(self,nq=None):
        """Determine and plot student response distributions for select questions

        Parameters
        ----------
        nq : int
            Questions for which distribution will be determined
        """

        if nq is None:
            nplots=np.arange(0,len(self.options)+1)
        elif isinstance(nq,int) or isinstance(nq,float):
            nplots=[nq]
        else:
            nplots=nq

        for i in nplots:

            plt.title('Question %i' % i)
            plt.scatter(self.options[i],self.rates[i])
            plt.scatter(self.options[i][self.answer_args[i]],self.rates[i][self.answer_args[i]],c='r')
            plt.xlabel('Possible Answers')
            plt.ylabel('Selection Rate')

            plt.show()
            plt.close()

    def question_difficulties(self):
        """Plot distribution of question difficulties
        """

        if len(self.qdiffs)>0:
            plt.hist(self.qdiffs)
            plt.xlabel('Question Difficulty')

            plt.show()
            plt.close()

            return self.qdiffs
    
    def _analyze(self):
        """Run analysis on assessment, calculating key parameters like mean, standard deviation, etc.
        """


        self.mean=np.mean(self.final_grades)
        self.std=np.std(self.final_grades)

        if len(self.scores)>0:
            self.ns,self.nq=self.scores.shape
            self.qmeans=np.mean(self.scores,axis=0)*100.0
            self.qstds=np.std(self.scores,axis=0)*100.0

        if len(self.options)>0 and len(self.submissions)>0:
            self.rates=np.zeros((self.options.shape))
            nq,no=self.rates.shape
            qsubs=self.submissions.T

            for i in range(0,nq):
                for j in range(0,no):
                    self.rates[i,j]=100.0*np.sum(qsubs[i]==self.options[i][j])/len(qsubs[i])

            if self.nq==0: self.nq=nq

        if len(self.rates)>0 and len(self.answer_args) > 0:
            self.qdiffs=self.rates[self.answer_args]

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
            print('ERROR: Please provide more identiying information')
            raise ValueError
        elif np.sum(matches)==0:
            print('ERROR: Student Not Found')
            raise ValueError
        else:
            return int(args[matches][0])



