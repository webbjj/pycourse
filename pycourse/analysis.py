import numpy as np
import matplotlib.pyplot as plt



def analyze(course,category=None,assessment=None,num=None):

    if category is None and assessment is None:
        grade_distribution(course.final_grades,grade_name='Final Grade')
    elif category is not None:
        for i in range(0,len(course.cat)):
            if category==course.cat[i]:
                grade_distribution(course.final_cat_grades[:,i],grade_name='%s Grade' % course.cat[i])

def grade_distribution(grades,grade_name='Grade'):

    plt.hist(grades)
    plt.xlabel(grade_name)
    plt.ylabel('N')
    plt.show()
    plt.close()

    print('MEAN: ',np.mean(grades))
    print('MEDIAN: ',np.median(grades))
    print('STD: ',np.std(grades))

    print('')

    ###Check grade distribution
    print('N < 50% :',np.sum(grades<50.0),np.sum(grades<50.0)/len(grades))
    print('N > 80% :',np.sum(grades>80.0),np.sum(grades>80.0)/len(grades))

def compare(course,xcat=None,xnum=None,ycat=None,ynum=None,npoly=1):

    #Clean up grade look up?
    if 'final' in xcat.lower():
        x=course.final_grades
    elif xcat is not None and xnum is None:
        for i in range(0,len(course.cat)):
            if xcat==course.cat[i]:
                x=course.final_cat_grades[:,i]
    else:
        for i in range(0,len(course.categories)):
            if xcat==course.categories[i]:
                x=course.grades[:,i+xnum-1]     

    if 'final' in ycat.lower():
        y=course.final_grades
    elif ycat is not None and ynum is None:
        for i in range(0,len(course.cat)):
            if ycat==course.cat[i]:
                y=course.final_cat_grades[:,i]
    else:
        for i in range(0,len(course.categories)):
            if ycat==course.categories[i]:
                y=course.grades[:,i+ynum-1]

    plt.scatter(x,y)
    if xnum is None:
        plt.xlabel('%s' % (xcat))   
    else:
        plt.xlabel('%s %s' % (xcat,xnum))

    if ynum is None:
        plt.ylabel('%s' % (ycat))   

    else:   
        plt.ylabel('%s %s' % (ycat,ynum))   

    plt.show()
    plt.close()

    fit,V=np.polyfit(x,y,npoly,cov=True)
    print('FIT:',fit)
    print('COV:',V)


