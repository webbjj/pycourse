import numpy as np
from .assessments import Assessment
from .accommodations import Accommodation
from .penalties import Penalty,penalty_calc,final_penalty_calc

from.outputs import *

class Course(object):

    def __init__(self,name,code=None,semester=None,year=None):
        """Course class

        Parameters
        ----------
        name : str
            Course Name
        code : str
            Course Code (default: None)
        semester : str
            Semester Name (default: None)
        year : float
            Year course is being run (default: None)
        """


        self.name=name
        self.code=code
        self.semester=semester
        self.year=year

        self.dformat='mdy'

        #Student information
        self.firstnames=np.array([])
        self.lastnames=np.array([])
        self.i_ds=np.array([])
        self.emails=np.array([])
        self.ns=0


        #Marking schemes and scheme numbers
        self.schemes=np.array([])
        self.nscheme=np.array([])

        #Asssesments, categories, and assessment numbers
        self.assessments=np.array([])
        self.categories=np.array([])
        self.nums=np.array([])

        #Unique Category names
        self.cat=np.array([]) 
        #Assessments per category
        self.ncat=np.array([])
        #Argument that matches assessments to category
        self.catarg=np.array([])
        #Category library
        self.cats=None

        #Accommodations
        self.accommodations=np.array([])

        #Penalties
        self.penalties=np.array([])

        #Grades
        self.final_grades=np.array([])
        self.all_grades=np.array([])

        #Assessment Weights (Default and actual) 
        self.weights0=np.array([])
        self.weights=np.array([])

        #Category Weights
        self.catweights0=np.array([])
        self.catweights=np.array([])


    
    def add_student(self,firstname,lastname,i_d,email):

        """Add a student to the course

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

        #Add empty accommodations and penalties
        self.accommodations=np.append(self.accommodations,Accommodation(firstname,lastname,i_d,email))
        self.penalties=np.append(self.penalties,Penalty(firstname,lastname,i_d,email))

        #Set marking scheme and final grade to 0, since not calculated yet
        self.nscheme=np.append(self.nscheme,0)
        self.final_grades=np.append(self.final_grades,0.0)

        self.ns=len(self.final_grades)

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

    def add_assessment(self,category,num,grades,scores=None,duedate=None,postdate=None,optional=False):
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

        #Add assessment category and number to global list
        self.categories=np.append(self.categories,category)
        self.nums=np.append(self.nums,num)

        #Update category arrays
        self._update_categories(category)

        #Add assessment object
        self.assessments=np.append(self.assessments,Assessment(category,num,grades,scores,duedate,postdate,optional))

        self.grades = np.array([a.final_grades for a in self.assessments]).T
        self.scores = np.array([a.scores for a in self.assessments]).T

        self._init_grade_arrays()

    def _update_categories(self,category):

        #Update unique category names, number of assessments per categories, and argument that matches an assessment to category

        if len(self.cat) == 0:
            self.cat=np.append(self.cat,category)
            self.ncat=np.append(self.ncat,1)
            self.catarg=np.append(self.catarg,0).astype(int)
        elif category not in self.cat:
            self.cat=np.append(self.cat,category)
            self.ncat=np.append(self.ncat,1)
            self.catarg=np.append(self.catarg,len(self.cat)-1).astype(int)

        else:
            arg=np.argwhere(self.cat==category).flatten()
            self.ncat[arg]+=1
            self.catarg=np.append(self.catarg,arg).astype(int)

        #Create category dictionary
        self.cats=dict(zip(self.cat, self.ncat))

    def _init_grade_arrays(self):

        #Update weight and grade arrays to be correct size

        #Default weights
        self.weights0=np.zeros([len(self.firstnames),len(self.assessments)])
        #Default category weights
        self.catweights0=np.zeros([len(self.firstnames),len(self.ncat)])

        #Contribution of each assessment to final grade
        self.final_grade_fracs=np.zeros([len(self.firstnames),len(self.assessments)])
        #Contribution of each category to final grade
        self.final_cat_fracs=np.zeros([len(self.firstnames),len(self.ncat)])
        #Grade in each category
        self.final_cat_grades=np.zeros([len(self.firstnames),len(self.ncat)])

        #Assessments that will be kept in final grade calculation
        self.keepers=np.ones([len(self.firstnames),len(self.assessments)])

        #Actual weights
        self.weights=np.zeros([len(self.firstnames),len(self.assessments)])
        #Actual category weights
        self.catweights=np.zeros([len(self.firstnames),len(self.ncat)])

    def add_accommodation(self,firstname=None,lastname=None,i_d=None,email=None,category=None,num=None,ndrops=None,nmisses=None):
        """Add an accommodation for a select student

        Parameters
        ----------
        firstname : str
            students first name (default : None)
        lastname : str
            students lastname (default : None)
        i_d : int
            students i_d (default : None)
        email : str
            students email address (default : None)
        category : str
            category that accommodation is to be applied (default: None)
        num : int
            assessment number within category that accommodation is to be appled (default: None)
        ndrops : int
            number of lowest assessments within category to be dropped for accommodated student
        nmisses : int
            number of missed assessments within category to be excused for accommodated student
        """

        student_arg = self._student_search(firstname,lastname,i_d,email)
        self.accommodations[student_arg].add_accommodation(category,num,ndrops,nmisses)


    def add_penalty(self,firstname=None,lastname=None,i_d=None,email=None,category=None,num=None,reduction=None,grade=None):
        """Add a penalty for a select student

        Parameters
        ----------
        firstname : str
            students first name (default : None)
        lastname : str
            students lastname (default : None)
        i_d : int
            students i_d (default : None)
        email : str
            students email address (default : None)
        category : str
            category that accommodation is to be applied (default: None)
        num : int
            assessment number within category that accommodation is to be appled (default: None)
        reduction : int or float
            Add a reduction of a certain value (default: None)
        grade : int or float
            Set assessment to a certain grade (default: None)
        """

        student_arg = self._student_search(firstname,lastname,i_d,email)
        self.penalties[student_arg].add_penalty(category,num,reduction,grade)


    def calc_grades(self,scheme):
        """Calculate final category grades and final grades for a single grading scheme

        Parameters
        ----------
        scheme : class
            Grading scheme for the course
        """

        self._init_grade_arrays()

        #Save scheme
        self.schemes=[scheme]

        for i in range(len(self.firstnames)):
            self.calc_grade(scheme,arg=i)

    def calc_grade(self,scheme,firstname=None,lastname=None,i_d=None,email=None,arg=None):
        """Calculate final category grades and final grades for a specific student
        Parameters
        ----------
        scheme : class
            Grading scheme for the course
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
        """


        #Unless arg is specifically given, search for student in course
        if arg is None:
            arg=self._student_search(firstname,lastname,i_d,email)

        #resync assessment grades in case of change
        self.grades[arg] = np.array([a.final_grades[arg] for a in self.assessments]).T

        #Since only one scheme is being used, set nscheme to 1
        self.nscheme[arg]=1

        self.weights0[arg]=self._calc_weights0(scheme)

        #Account for optional assessments, allowed misses, and reweighting schemes
        self.final_grades[arg],self.final_cat_fracs[arg],self.keepers[arg],self.weights[arg]=self._calc_student_grade(self.grades[arg],scheme,self.weights0[arg],accommodation=self.accommodations[arg],penalty=self.penalties[arg])
        #Determine each assessments contribution to the final grade
        self.final_grade_fracs[arg]=self.grades[arg]*self.weights[arg]/100.0

        #Determine category weights
        for i in range(len(self.ncat)):
            self.catweights0[arg,i]=np.sum(self.weights0[arg][self.catarg==i])
            self.catweights[arg,i]=np.sum(self.weights[arg][self.catarg==i])

        #Determine category grades
        self.final_cat_grades[arg]=100.0*np.divide(self.final_cat_fracs[arg], self.catweights[arg], out=np.zeros_like(self.final_cat_fracs[arg], dtype=float), where=self.catweights[arg]!=0)


    def optimize_grades(self,schemes):
        """Calculate final category grades and final grades using the scheme that maximizes grade

        Parameters
        ----------
        schemes : class
            Grading schemes for the course
        """

        self._init_grade_arrays()

        #Save schemes
        self.schemes=schemes
        #Set optimal scheme to 1 by default
        self.nscheme=np.ones(len(self.firstnames))

        for i in range(len(self.firstnames)):
            self.optimize_grade(schemes,arg=i)


    def optimize_grade(self,schemes,firstname=None,lastname=None,i_d=None,email=None,arg=None):
        """Calculate final category grades and final grades using the scheme that maximizes grade

        Parameters
        ----------
        schemes : class
            Grading schemes for the course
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
        """

        #Unless arg is specifically given, search for student in course
        if arg is None:
            arg=self._student_search(firstname,lastname,i_d,email)

        #resync assessment grades in case of change
        self.grades[arg] = np.array([a.final_grades[arg] for a in self.assessments]).T

        final_grades=np.zeros(len(schemes))

        for i,scheme in enumerate(schemes):

            weights0=self._calc_weights0(scheme)
            final_grade,final_cat_grade,keepers,weights=self._calc_student_grade(self.grades[arg],scheme,weights0,accommodation=self.accommodations[arg],penalty=self.penalties[arg])
            final_grades[i]=final_grade

        maxscheme=np.argmax(final_grades)
        self.calc_grade(schemes[maxscheme],arg=arg)
        self.nscheme[arg]=maxscheme+1

    def _calc_weights0(self,scheme):
        weights0=np.zeros(len(self.assessments))
        # Each assessment's weight is either:
        #   - its category's total weight divided equally among all assessments in that category, or
        #   - a specific subscheme weight if the category uses unequal weighting.
        subscheme_index = {cat: 0 for cat in self.cat}

        for j, assess in enumerate(self.assessments):
            cat = assess.category
            if scheme.subscheme[cat]:
                weights0[j] = scheme.subweights[cat][subscheme_index[cat]]
                subscheme_index[cat] += 1
            else:
                weights0[j] = scheme.weights[cat] / self.cats[cat]

        return weights0

    def _calc_student_grade(self,grades,scheme,weights0,accommodation=None,penalty=None):

        npass=dict(zip(self.cats.keys(),np.zeros(len(self.ncat))))
        keepers=np.ones(len(grades),dtype=bool)
        final_cat_grade=np.zeros(len(self.ncat))

        #Check to see if weights should be optimized:
        for i in range(len(scheme.categories)):
            cat=scheme.categories[i]
            if scheme.subscheme[cat] and scheme.optimize[cat]:
                subweights=scheme.subweights[cat]
                weightsortargs=np.flip(np.argsort(scheme.subweights[cat]))
                catmatcharg=np.argwhere((self.categories==cat)*keepers).flatten()
                maxsortargs=np.flip(np.argsort(grades))
                nmatch=0
                for maxarg in maxsortargs:
                    if maxarg in catmatcharg:
                        weights0[maxarg]=subweights[weightsortargs[nmatch]]
                        nmatch+=1

        #Set allowed misses, drops and optional assignments to non-keepers
        for j in range(len(self.assessments)):

            cat=self.assessments[j].category
            num=self.assessments[j].num

            if accommodation is not None:

                if len(accommodation.categories)>0:
                    if cat in accommodation.categories:

                        acc_nums = [accommodation.nums[k] for k in range(len(accommodation.categories))
                                    if accommodation.categories[k] == cat]

                        if num in acc_nums:
                            keepers[j]=False
                            nmiss_extra=0
                        elif cat in accommodation.nmisses.keys():
                            nmiss_extra=accommodation.nmisses[cat]
                        else:
                            nmiss_extra=0
                    else:
                        nmiss_extra=0
                else:
                    nmiss_extra=0
            else:
                nmiss_extra=0

            if self.assessments[j].optional and grades[j]==0 and keepers[j]:
                keepers[j]=False
            elif not self.assessments[j].optional and grades[j]==0 and npass[cat] < (scheme.nmisses[cat]+nmiss_extra) and keepers[j]:
                npass[cat]+=1
                keepers[j]=False

        for j in range(len(self.ncat)):
            cat=self.cat[j]
            ndrop=scheme.ndrops[cat]

            if accommodation is not None:
                if cat in accommodation.ndrops.keys():
                    ndrop+=accommodation.ndrops[cat]

            if ndrop>0:

                cat=scheme.categories[j]
                catmatcharg=np.argwhere((self.categories==cat)*keepers).flatten()
                minsortargs=np.argsort(grades)

                ndropmatch=0
                for minarg in minsortargs:
                    if minarg in catmatcharg:
                        keepers[minarg]=False
                        ndropmatch+=1
                    if ndropmatch==ndrop:
                        break


        #Find new weights           
        weights=np.zeros(len(self.assessments))

        for j in range(len(self.ncat)):

            cat=scheme.categories[j]

            catmatch=(self.categories==cat)
            catmatchcount=(self.categories==cat)*keepers

            if scheme.reweighting[cat]=='internal':
                totweight0=scheme.weights[cat]
                totweights=np.sum(weights0[catmatchcount])

                if totweights==0.0:
                    weights[catmatchcount]=0.0
                else:
                    weights[catmatchcount]=weights0[catmatchcount]*totweight0/totweights

                #Sanity Check
                diff = abs(np.sum(weights[catmatchcount]) - scheme.weights[cat])
                if diff > 0.001:
                    raise ValueError(
                        f"Grade calculation error as category weights don't match for {cat}:"
                        f"{np.sum(weights[catmatchcount])} should equal {scheme.weights[cat]}"
                    )

            elif scheme.reweighting[cat]=='external':
                if np.sum(catmatchcount)>0:
                    weights[catmatchcount]=weights0[catmatchcount]
            #Else assume external anyway, but keep else anyway for future options
            else:
                if np.sum(catmatchcount)>0:
                    weights[catmatchcount]=weights0[catmatchcount]

        for j in range(len(self.ncat)):

            cat=scheme.categories[j]
            catmatch=(self.categories==cat)
            catmatchcount=(self.categories==cat)*keepers

            if scheme.reweighting[cat]!='external' and scheme.reweighting[cat]!='internal':

                weight_diff=np.sum(weights0[catmatch])-np.sum(weights[catmatch])
                if weight_diff>0:


                    for k in range(len(self.ncat)):
                        newcat=scheme.categories[k]
                        if scheme.reweighting[cat]==newcat:
                            newcatmatch=(self.categories==newcat)
                            newcatmatchcount=(self.categories==newcat)*keepers
                            weights[newcatmatchcount]+=weight_diff/np.sum(newcatmatchcount)
                        

        #Scale keeper weights (guard against all-zero when every optional is missed)
        if 0.0 < np.sum(weights) < 100.0:
            weights*=100.0/np.sum(weights)

        #Find penalties
        penalties=penalty_calc(self,grades,penalty)

        #Calculate final grade and final category grades
        final_grade=np.sum(weights*(grades+penalties))/100.0


        final_penalty=final_penalty_calc(self,final_grade,penalty)
        final_grade+=final_penalty

        for j in range(len(self.ncat)):
            cat=scheme.categories[j]
            catmatchcount=(self.categories==cat)*keepers

            final_cat_grade[j]=np.sum(weights[catmatchcount]*(grades[catmatchcount]+penalties[catmatchcount]))/100.0

        #Sanity check
        diff=abs(np.sum(final_cat_grade) - final_grade + final_penalty)
        if diff > 0.001:
            raise ValueError(
                f"Grade category calculation error as:"
                f"{np.sum(final_cat_grade)} - {final_grade} + {final_penalty} should be near zero"
            )

        return final_grade,final_cat_grade,keepers,weights

    def find_student(self,firstname=None,lastname=None,i_d=None,email=None):
        return self._student_search(firstname=firstname,lastname=lastname,i_d=i_d,email=email)

    def student_search(self,firstname=None,lastname=None,i_d=None,email=None):
        return self._student_search(firstname=firstname,lastname=lastname,i_d=i_d,email=email)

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

    def output(self,identifier='i_d',filename='output.csv',header=True,assessments=False,categories=False,weights=False,duedates=False,postdates=False,lettergrade=False,roundup=False,roundto50=None,subset=None,defer=None):
        """output final grades and potentially other details

        Parameters
        ----------
        identifier : str
            A single str or array of strings with identifying information to be outputted (e.g. 'firstname', 'lastname', 'email', and/or 'i_d') (default: 'i_d')
        filename : str
            Name of file to output data to (default: 'output.csv')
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
            If True, final grades will be rounded up to the nearest integer value
        roundto50 : None
            If set, all final grades between roundto50 and 50.0 will be rounded to 50.0 (default : None)
        subset : None
            If set, a boolean array that marks the subset of students whose data should be output (default: None)
        """

        output(self,identifier=identifier,filename=filename,header=header,assessments=assessments,categories=categories,weights=weights,duedates=duedates,postdates=postdates,lettergrade=lettergrade,roundup=roundup,roundto50=roundto50,subset=subset,defer=defer)


    def assessment_breakdown(self,firstname=None,lastname=None,i_d=None,email=None,arg=None):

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

        assessment_breakdown(self,firstname=firstname,lastname=lastname,i_d=i_d,email=email,arg=arg)

    def grade_breakdown(self,firstname=None,lastname=None,i_d=None,email=None,arg=None):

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

        grade_breakdown(self,firstname=firstname,lastname=lastname,i_d=i_d,email=email,arg=arg)

    def petition(self,firstname=None,lastname=None,i_d=None,email=None,arg=None,separate=None):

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
        """

        petition(self,firstname=firstname,lastname=lastname,i_d=i_d,email=email,arg=arg,separate=separate)
