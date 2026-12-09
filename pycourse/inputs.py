import numpy as np
import json
import re
import csv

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

    # Defaults for course data, if not in classfilename
    DEFAULT_COURSE = {"name": course.name, "code": course.code, "semester": course.semester, "year": course.year}
     
    # Deafults for student data, if not in classfilename
    DEFAULT_STUDENTS = {"firstname": ["First name","first name"],
                        "lastname":  ["Last name","last name"],
                        "i_d":       ["ID number","student number"],
                        "email":     ["Email address","email"]}


    #Load in class file

    if isinstance(classfilename, str):
        with open(classfilename, "r", encoding="utf-8-sig") as f:
            coursedata = json.load(f) 
    elif isinstance(classfilename, dict):
        coursedata=classfilename
        
    #Load in gradebook
    if isinstance(gradefilename,str):
        with open(gradefilename, 'r', encoding='utf-8-sig', newline='') as f:
            rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    elif hasattr(gradefilename, "read"):
        text = gradefilename.read()
        rows=text.decode("utf-8-sig") if isinstance(text, bytes) else text.lstrip("﻿")

    header = [h.strip() for h in rows[0]]
    gradebook = np.array(rows[1:], dtype=str)

    #Load in course data from class file
    course_info = {**DEFAULT_COURSE, **coursedata.get("course", {})}

    #Load in student data from class file 
    students = {**DEFAULT_STUDENTS, **coursedata.get("students", {})}

    #Add assessment information from class file 
    #Note the JSON file might be just assessments based on older setup file format    
    assessments=coursedata.get("assessments",coursedata)

    #Load in gradebook

    #Students:
    student_cols=[]
    for identifier,keywords in students.items():

        if isinstance(keywords, str):
            keywords = [keywords]

        cols = sorted({i for kw in keywords
                         for i, h in enumerate(header)
                         if _header_matches(kw, h.strip())})

        if len(cols) != 1:
            found = [header[i].strip() for i in cols]
            raise ValueError(f'Student field "{identifier}" ({keywords}) matched '
                             f'{len(cols)} gradebook columns: {found}')
        student_cols.append(cols[0])


    #Assessments:
    assess_cols = {}
    for assess, keywords in assessments.items():
        cols = [i for i, h in enumerate(header) if _header_matches(assess, h.strip())]
        if len(cols) != 1:
            found = [header[i].strip() for i in cols]
            raise ValueError(f'Assessment field "{assess}" matched {len(cols)} gradebook columns: {found}')
        assess_cols[assess] = cols[0]


    #Add gradebook information to course

    #Course Data
    course.name     = course_info["name"]
    course.code     = course_info["code"]
    course.semester = course_info["semester"]
    course.year     = course_info["year"]

    course.add_students(gradebook[:,student_cols[0]],gradebook[:,student_cols[1]],gradebook[:,student_cols[2]],gradebook[:,student_cols[3]])

    for assess, keywords in assessments.items():
        i = assess_cols[assess]
        course.add_assessment(keywords[0], int(keywords[1]), _parse_grades(gradebook[:, i].tolist()),
                              duedate=keywords[2], postdate=keywords[3])

def _header_matches(assess, header):
    pattern = r'(?<![\w.])' + re.escape(assess) + r'(?![\w.])'
    return re.search(pattern, header) is not None


def _parse_grades(values):

    #Default assessments will just be all other columns, and assesment number grows by 1...
    DEFAULT_MISSING = ["", "-"]

    """'85', '85.00 %', '-' or '' → float or None (None = no grade recorded)."""
    if isinstance(values,str):
        values=np.array([values])

    v=np.char.strip(np.char.strip(np.char.strip(values),'%'))
    
    missing_indx = np.isin(v, list(DEFAULT_MISSING))
    v = np.where(missing_indx, "0", v)

    try:
        return v.astype(float)
    except ValueError:
        raise ValueError(f'element in "{v}" is not a grade.')

    
    return v