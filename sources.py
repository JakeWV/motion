"""One complete credit for each source. The catalog, the website, the packs and the search tools all use these."""
BY4,BY3,ZERO,APACHE=('https://creativecommons.org/licenses/by/4.0/','https://creativecommons.org/licenses/by/3.0/',
                     'https://creativecommons.org/publicdomain/zero/1.0/','https://www.apache.org/licenses/LICENSE-2.0')
# key: license, license address, title and makers, where it comes from, how it was recorded, must it be credited
SOURCES={
 'Kyokushin':('CC0',ZERO,'Kyokushin karate motion capture by Agnieszka Szczęsna, Monika Błaszczyszyn and Magdalena Pawlyta','https://doi.org/10.6084/m9.figshare.c.4981073','recorded with markers',False),
 'DeCIMo':('CC BY 4.0',BY4,'"Full Body Motion Capture of Single Individuals Following External Perturbations from Different Directions" by Thomas Chatagnon (DeCIMo)','https://doi.org/10.5281/zenodo.10512652','recorded with markers',True),
 'Overarm':('CC0',ZERO,'Overarm Throwing Practice (Figshare)','','recorded with markers',False),
 'ACCAD':('CC BY 3.0',BY3,'"Open Motion Project", motion capture data made available by the Advanced Computing Center for the Arts and Design (ACCAD) at The Ohio State University','https://accad.osu.edu/research/motion-lab/mocap-system-and-data','recorded with markers',True),
 '100STYLE':('CC BY 4.0',BY4,'"100STYLE Dataset" by Ian Mason, Sebastian Starke and Taku Komura','https://doi.org/10.5281/zenodo.8127870','recorded, inertial suit',True),
 'CMU':('CMU terms, no resale of the data','http://mocap.cs.cmu.edu','The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. BVH conversion by Bruce Hahne (cgspeed.com)','http://mocap.cs.cmu.edu','recorded with markers',True),
 'Quaternius':('CC0',ZERO,'Universal Animation Library 1 and 2 by Quaternius','https://quaternius.com','keyframed by a person',False),
 'RoboMoCap':('CC BY 4.0',BY4,'"RoboMoCap: A Large-Scale Whole-Body Motion Capture Dataset with Egocentric Vision for Robot Learning" by Mayur Deshmukh, Junyi Li, Aaron Tung, Nikash Bhardwaj, Ademi Adeniji, Vincent Liu, Michael Cho and Jiafei Duan (BitRobot)','https://huggingface.co/datasets/BitRobot/robomocap','recorded with markers',True),
 'OpenLoong':('Apache 2.0',APACHE,'OpenLoong motion capture data','https://huggingface.co/datasets/OpenLoong/mocap_dataes','recorded, method not stated',True),
 'hhtools Parkour':('Apache 2.0',APACHE,'hhtools Parkour Mocap by YaojieShen, from the GLB edition by codepawl','https://huggingface.co/datasets/YaojieShen/hhtools_parkour_mocap','recorded with markers',True),
 'Jake Vallens':('CC BY 4.0',BY4,'Motion directed by Jake Vallens','https://jakevallens.com/motion','keyframed with AI agents',True),
}
MAPPING='Mapped to the shared skeleton, cleaned and tagged by Jake Vallens, Project Motion (https://jakevallens.com/motion), CC BY 4.0.'


def credit(source):
    """Everything a license asks for in one line: who, what, where, which license, and that it was changed."""
    license,address,title,link,_,_=SOURCES[source]
    if source=='CMU':
        return (f'{title}. CMU terms: free for research and commercial projects. You may include the data in products you sell, '
                f'but you may not resell the data itself, even in converted form. Changed: mapped to the shared skeleton, cleaned and tagged by Jake Vallens, '
                'Project Motion (https://jakevallens.com/motion). The CC BY 4.0 license of the mapping does not change CMU\'s terms for the recording.')
    where=f', {link}' if link else ''
    return f'{title}{where}. License: {license}, {address}. Changed: {MAPPING}'
