import cerebro
import time
import os


file_ex = ['.mp4','.mov' ]

mirada_path = 'C:/Program Files/Cerebro/mirada.exe'
mirada_path = '/Applications/Cerebro/Mirada'

def get_last(attachs, current_task_id):
	ret_attachs = []

	eventids = set([att[0] for att in attachs])
	
	db = cerebro.db.Db()
	event_tasks = db.execute("select uid, taskid from \"eventQuery\"(%s::bigint[]);", eventids)
	taskids = set([tsk[1] for tsk in event_tasks])
	tasks_data = db.execute("select uid, parent, name from \"taskQuery_11\"(%s::bigint[]);", taskids)  # , name
	events = {event[0]: event[1] for event in event_tasks}
	tasks = {task[0]: task[1] for task in tasks_data}
	
	task_attachs = {}
	for att in attachs:
		tid = events[att[0]]
		parent = tasks[tid]

		if not task_attachs.get(parent):
			att.append(tid)
			att.append(parent)		
			task_attachs.setdefault(parent, att)			
		else:
			last_att = task_attachs[parent]

			if (att[4] > last_att[4]) or (att[3] > last_att[3]):
				att.append(tid)
				att.append(parent)				
				task_attachs[parent] = att
					
	ret_attachs = sorted(list(task_attachs.values()), key=lambda x: x[7])

	return ret_attachs

def open_files_mirada(attachs):
	mirada_attachs = []
	#files_list=[]
	for att in attachs:
		mirada_attachs.append((att[6], att[0], att[4]))
	#	files_list.append(cerebro.cargador.file_name_form_hash(att[1]))
	cerebro.gui.mirada_open(mirada_attachs)

def search_attaches_parents( prj_id, task_names):
	db = cerebro.db.Db()
	inlist = ("'"+"','".join(task_names)+"'").lower()
	query_text = '''
		t.flags & 0000001 = 0

		and 
		((lower(a.originalfilename) LIKE lower('%{0}')) or (lower(a.originalfilename) LIKE lower('%{1}')))
		and
		(
		a.tag = 0
		)
		and 
		(lower(t.cc_url) in ({2}))'''.format(file_ex[0], file_ex[1], inlist)
    #		and e.del = 0
	#	and a.del = 0
	#	and t.cc_status != 2927339757822499339
    
#	cerebro.gui.information_box('Query_text',  str(query_text))
	attachs = db.execute("select * from \"search_Attachments\"(%s::bigint[], ''::text, %s::text, 10000);", prj_id, query_text)
#	cerebro.gui.information_box('Query_text',  str(attachs))
	
	attachs = [att[0] for att in attachs]
	attachs = db.execute("select eventid, hash, originalfilename, uid, groupid, creationtime from \"attachQuery_01\"(%s::bigint[]) where tag=0;", attachs)

#	cerebro.gui.information_box('Query_text',  str(attachs))

	attachs = get_last(attachs, 0) # ctask)

	return attachs

def sshots():
	ctasks = cerebro.core.selected_tasks()
	task_names = [str(ctask.parent_url())+str(ctask.name())+'/' for ctask in ctasks]
#	cerebro.gui.information_box('ctasks', str(task_names))
	prj_id = [ctasks[0].project_id()]
#	cerebro.gui.information_box('call info', str(prj_id))
	attachs = search_attaches_parents( prj_id, task_names)
#	cerebro.gui.information_box('call info', str(attachs))
	preload_attaches(attachs, prj_id[0])
	####
	if attachs:
		open_files_mirada(attachs)

def preload_attaches(attachs, prj_id):
	db = cerebro.db.Db()
	ret_val = []
	for att in attachs:
		fname = cerebro.cargador.file_name_form_hash(att[1])
		if fname == '' or fname == None:
			ret_val.append(att[1])
		all_atts_from_group = db.execute('select * from "listAttachmentsArrayGroup"(%s::integer[]);', [att[4]]) # все вложения группы
		for all_att in all_atts_from_group:
			if all_att[6] == 4:
				fname = cerebro.cargador.file_name_form_hash(all_att[5]) # all_att[5] - hash
				#cerebro.gui.information_box('Download files', str(all_att))
				if fname == '' or fname == None:
					ret_val.append(all_att[5])
	#cerebro.gui.information_box('Download files', str(len(ret_val)))
	prgbar = cerebro.gui.ProgressBox('Progress...', 0, len(ret_val)*100+1)
	prgbar.set_label('Loading Files')
	prgbar.show()
	i=len(ret_val)*100+1
	if len(ret_val)>0:
		for file_id in ret_val:
			cerebro.cargador.download_file(file_id, prj_id)
	
	while len(ret_val)>0:
		time.sleep(1)
		ret_val = []
		for att in attachs:
			fname = cerebro.cargador.file_name_form_hash(att[1])
			if fname == '' or fname == None:
				ret_val.append(att[1])
		prgbar.set_value(i - len(ret_val)*100)
		if prgbar.was_canceled() == True: # проверяем, не отменил ли пользователь операцию
			break
	prgbar.close()

		
		
def main():
	taskNavMenu = cerebro.actions.TaskNavigatorMenu()
	taskNavMenu.add_action('series2.lib.action.sshots',	'Выбранные сцены в Mirada', '')
	taskSearchMenu = cerebro.actions.TaskSearchMenu() # получили контекстное меню задачи
	taskSearchMenu.add_action('series2.lib.action.sshots',	'Выбранные сцены в Mirada', '')
