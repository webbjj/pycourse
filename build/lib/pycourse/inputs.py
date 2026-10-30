import numpy as np
import json
import re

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
        Print matching information to screen (default: False)
    """

    with open(classfilename, "r", encoding="utf-8-sig") as f:
        assessments = json.load(f) 
        
    file=open(gradefilename,'r')
    header=file.readline().split(',')
    file.close()
    
    gradebook=np.loadtxt(gradefilename,skiprows=1,dtype=str,delimiter=',') 

    course.add_students(gradebook[:,0],gradebook[:,1],gradebook[:,2],gradebook[:,3])
        
    for assess, keywords in assessments.items():
        cols = [i for i, h in enumerate(header) if header_matches(assess, h.strip())]
        if len(cols) != 1:
            found = [header[i].strip() for i in cols]
            raise ValueError(f'"{assess}" matched {len(cols)} gradebook columns: {found}')
        i = cols[0]
        course.add_assessment(keywords[0], keywords[1], gradebook[:, i].tolist(),
                              duedate=keywords[2], postdate=keywords[3])

def header_matches(assess, header):
    pattern = r'(?<![\w.])' + re.escape(assess) + r'(?![\w.])'
    return re.search(pattern, header) is not None