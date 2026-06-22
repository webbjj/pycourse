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
        self.grades0 = copy.copy(self.grades)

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
        self.options=np.array([])
        self.answers=np.array([])
        self.answer_args=np.array([])
        self.nq=0
        self.ns=0

        self.rates=np.array([])
        self.qdiffs=np.array([])

        self._analyze()

    def add_student(self,firstname,lastname,i_d,email):

        """Add a student to the accomodation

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
        """Add an array of students to the course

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


    def add_submissions(self,submissions=None,scores=None):


        if submissions is not None: 
            self.submissions=submissions

        if scores is not None:
            nstudents,nquestions=scores.shape
            for i in range(0,nstudents):
                self.scores=np.append(self.scores,np.vectorize(self._safe_float)(scores[i]))

            self.scores=np.reshape(self.scores,(nstudents,nquestions))

        self._analyze()

    def add_questions(self,answers=None,options=None):

        if options.ndim == 1:
            no=len(options)
            options=np.tile(options,len(answers))
            options=np.reshape(options,(len(answers),no))

        nq,no=options.shape

        for i in range(0,nq):
            if options is not None: self.options=np.append(self.options,options[i])
            if answers is not None: self.answers=np.append(self.answers,answers[i])

            if answers is not None and options is not None:
                self.answer_args=np.append(self.answer_args,np.in1d(options[i], answers[i]))

        if options is not None: 
            self.options=np.reshape(self.options,(nq,no))
            if answers is not None:
                self.answer_args=np.reshape(self.answer_args,(nq,no)).astype(bool)

        self._analyze()

    def adjust(self,qargs,treatment='bonus'):
        if treatment=='bonus':
            self.grades=100.0*(self.grades0*self.nq/100.0)/(self.nq-len(qargs))
        elif treatment=='drop':
            for i in range(0,len(self.scores)):
                new_scores=copy.copy(self.scores[i])
                nq=self.nq
                for j in range(0,len(qargs)):
                    if new_scores[int(qargs[j])]==0.:
                        nq-=1

                if nq!=self.nq:
                    new_score_sum=np.sum(new_scores)
                    self.grades[i]=100.0*new_score_sum/nq
        elif treatment=='reset':
            self.grades=copy.copy(self.grades0)

        self.grades[self.grades>100]=100.0

        self._analyze()

    def question_distributions(self,nq=None):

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

        if len(self.qdiffs)>0:
            plt.hist(self.qdiffs)
            plt.xlabel('Question Difficulty')

            plt.show()
            plt.close()

            return self.qdiffs
    
    def _analyze(self):

        self.mean=np.mean(self.grades)
        self.std=np.std(self.grades)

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
        try:
            return float(x)
        except (ValueError, TypeError):
            return 0.0

    def _remove_percentage(self,x):

        match = re.search(r'-?\d+\.?\d*', x)
        return float(match.group()) if match else 0.0




