import numpy as np

class Assessment(object):

    def __init__(self,category,num,arg,grades,duedate=None,postdate=None,optional=False):
        self.category=category
        self.num=num
        self.catarg=arg
        self.grades=np.array(grades)
        self.duedate=duedate
        self.postdate=postdate
        self.optional=optional

        for i in range(0,len(self.grades)):
            if self.grades[i]=='-':
                self.grades[i]=0.0
            else:
                self.grades[i]=float(self.grades[i])

        self.grades=self.grades.astype(float)