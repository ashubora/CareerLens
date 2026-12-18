import re
SKILL_BANK = ['python','java','javascript','typescript','c++','sql','html','css','react','angular','node.js','flask','django','machine learning','deep learning','data analysis','pandas','numpy','scikit-learn','tensorflow','pytorch','aws','azure','docker','kubernetes','git','excel','power bi','tableau','communication','project management','salesforce','marketing','seo','recruiting','accounting','autocad','solidworks']
def extract_skills(text):
    t = text.lower()
    return sorted({s for s in SKILL_BANK if re.search(r'(?<![\w+#.])'+re.escape(s)+r'(?![\w+#.])', t)})
