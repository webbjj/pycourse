import numpy as np
import json

def load_gradebook(course,gradefilename,classfilename,verbose=False):
    
    """read student information and grades from gradebook

    Parameters
    ----------
    course : class
        A course class object with final grades calculated
    gradefilename : str
        Name of gradebook (CSV format required)
    classfilename : str
        Name of JSON file containing assessment information
    verbose : bool
        Print matching information to screeen (default: False)
    """

    with open(classfilename, "r", encoding="utf-8") as f:
        assessments = json.load(f) 
        
    file=open(gradefilename,'r')
    header=file.readline().split(',')
    file.close()
    
    gradebook=np.loadtxt(gradefilename,skiprows=1,dtype=str,delimiter=',') 

    course.add_students(gradebook[:,0],gradebook[:,1],gradebook[:,2],gradebook[:,3])
        
    for assess, keywords in assessments.items():
        for i in range(0,len(header)):
            if assess in header[i]:
                if verbose: print(i,header[i],assess,keywords)
                course.add_assessment(keywords[0],keywords[1],gradebook[:,i].tolist(),duedate=keywords[2],postdate=keywords[3])
