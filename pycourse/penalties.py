import numpy as np

class Penalty(object):
    def __init__(self,firstname,lastname,i_d,email):

        """Add a student penalty instance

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

        self.firstname=firstname
        self.lastname=lastname
        self.i_d=i_d
        self.email=email

        self.categories=[]
        self.nums=[]
        self.reductions=[]
        self.grades=[]

    def add_penalty(self,category,num=None,reduction=None,grade=None):

        """
        category : str
            category that penalty will be applied to
        num : int
            Assessment number within category for penalty (default : None)
        reductions : int or float
            Add a reduction of a certain value (default: None)
        grades : int or float
            Set new grade with penalty (default: None)
        """

        #Can only set a penalty for either one assessment or one category
        if reduction is not None and grade is not None:
            print('Can only specify one reduction')
            return -1

        else:
            self.categories.append(category)
            self.nums.append(num)

            self.reductions.append(reduction)
            self.grades.append(grade)

def penalty_calc(course,grades,penalty):

    """Calculate penalty to a specific assessment

    Parameters
    ----------
    course : class
        A course class object with final grades calculated
    grades : float
        array of student's grades
    penalty : class
        penalty object
    """


    penalties=np.zeros(len(grades))
    for j in range(0,len(course.assessments)):
        cat=course.assessments[j].category
        num=course.assessments[j].num
        if len(penalty.categories)>0:
            for k in range(0,len(penalty.categories)):

                if penalty.categories[k]==cat and penalty.nums[k]==num:
                    if penalty.reductions[k] is not None:
                        penalties[j]+=penalty.reductions[k]
                    elif penalty.grades[k] is not None:
                        penalties[j]=penalty.grades[k]-grades[j]
                    #print('DEBUG PEN',cat,num,penalties[j])

    return penalties


def final_penalty_calc(course,final_grade,penalty):

    """Calculate penalty to final grade

    Parameters
    ----------
    course : class
        A course class object with final grades calculated
    final_grade : float
        student's final grade
    penalty : class
        penalty object
    """

    final_penalty=0.0

    if len(penalty.categories)>0:
        for j in range(0,len(penalty.categories)):
            pcat=penalty.categories[j]
            if pcat=='Total' or pcat=='Overall' or pcat=='Final':
                if penalty.reductions[j] is not None:
                    final_penalty=penalty.reductions[j]
                elif penalty.grades[j] is not None:
                    final_penalty=penalty.grades[j]-final_grade

    return final_penalty
